"""Compare real keyboard actions on a keyed option list, including unresolved DOM references."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

ENTRY = Path("examples/comboboxes/src/Navigation.rv")
FIXTURES = Path(__file__).resolve().parent / "reference"


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(step):
    nodes = step["elements"]
    editor, = [n for n in nodes if n["role"] == "EditableComboBox"]
    active = editor["ariaActiveDescendant"]
    current = None
    if active is not None:
        if editor["ariaActiveDescendantId"] is None:
            current = "unresolved"
        else:
            row, = [n for n in nodes if n["id"] == editor["ariaActiveDescendantId"]]
            if row["role"] != "Option" or row["elementId"] != active:
                raise ValueError("unexpected active target")
            current = row["label"]

    def label(prefix):
        value, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix)]
        if not value.endswith("."):
            raise ValueError(value)
        return value[len(prefix):-1]

    names = label("Rows ")
    return dict(value=editor["value"], expanded=editor["expanded"], focused=editor["focused"],
                current=current, rows=names.split(",") if names else [], history=label("History "))


def main(cli, renderer, reference, recheck=None):
    plans = read(FIXTURES / "combobox_navigation.json")
    if digest(FIXTURES / "combobox_navigation.jsx") != digest(reference / "source.jsx"):
        raise ValueError("reference source mismatch")
    root = Path("target/rust").resolve()
    root.mkdir(exist_ok=True, parents=True)
    out = Path(tempfile.mkdtemp(prefix="combo-navigation-", dir=root))
    print(out, flush=True)
    expected, jobs, actions = {}, [], {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for name, keys in plans.items():
                key = f"{theme}-{scale}-{name}"
                record = read(reference / (key + ".json"))
                if (record["theme"], record["scale"], record["name"], record["keys"], record["version"],
                    record["browser"].split(".")[0], len(record["states"])) != (
                        theme, scale, name, keys, "9.75.0", "159", len(keys)):
                    raise ValueError(key)
                expected[key] = record["states"]
                commands = [{"focus": "Colors"}, {"advanceMs": 32}]
                for action in keys:
                    commands.extend([{"key": action}, {"advanceMs": 32}, {"tree": True}])
                scenario = out / (key + ".json")
                actions[key] = commands
                if not recheck:
                    save(scenario, commands)
                jobs.append(dict(id=key, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))
    trace = out / "trace.json"
    report = dict(cli=digest(cli), fixture=digest(ENTRY), reference=str(reference.resolve()), cases={}, issues=[])
    if recheck:
        previous = read(recheck / "report.json")
        if "rechecked" in previous:
            raise ValueError("supply the original capture directory")
        for field in ("cli", "fixture", "reference"):
            if report[field] != previous[field]:
                raise ValueError(f"changed {field}")
        captured = read(recheck / "jobs.json")
        for job, saved in zip(jobs, captured, strict=True):
            filename = job["id"] + ".json"
            if (Path(saved["scenario"]).name != filename or
                    {**saved, "scenario": job["scenario"]} != job or
                    read(recheck / filename) != actions[job["id"]]):
                raise ValueError(f"changed scenario {filename}")
        source = recheck / "trace.json"
        if "traceHash" in previous and digest(source) != previous["traceHash"]:
            raise ValueError("changed trace")
        trace = source
        report["rechecked"] = str(recheck.resolve())
    else:
        save(out / "jobs.json", jobs)
        run = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", ENTRY, "--engine", "native",
                              "--ruvis-path", renderer, "--matrix", out / "jobs.json", "--json"], capture_output=True)
        (out / "trace.json").write_bytes(run.stdout)
        (out / "stderr.log").write_bytes(run.stderr)
        run.check_returncode()
    report["traceHash"] = digest(trace)
    report["referenceHashes"] = {key: digest(reference / (key + ".json")) for key in expected}
    if recheck and "referenceHashes" in previous and previous["referenceHashes"] != report["referenceHashes"]:
        raise ValueError("changed reference records")
    for case, key in zip(read(trace)["cases"], expected, strict=True):
        if case["id"] != key or case["exitCode"] or not case["result"]["ok"]:
            raise ValueError(key)
        steps = case["result"]["steps"]
        if len(steps) != len(expected[key]) * 3 + 2:
            raise ValueError(key)
        commands = actions[key]
        for step, action in zip(steps, commands, strict=True):
            if not step["ok"] or [step["action"]] != list(action):
                raise ValueError(f"unexpected step in {key}")
        actual = [decode(step) for step in steps[4::3]]
        report["cases"][key] = actual
        for i, (a, b) in enumerate(zip(actual, expected[key], strict=True)):
            for field in sorted(a.keys() | b.keys()):
                if a[field] != b[field]:
                    report["issues"].append([key, i, field, a[field], b[field]])
    if recheck and (previous["cases"] != report["cases"] or previous["issues"] != report["issues"]):
        raise ValueError("replay does not reproduce the recorded comparison")
    report["absentVsUnresolved"] = sum(
        field == "current" and native is None and web == "unresolved"
        for _, _, field, native, web in report["issues"]
    )
    report["byField"] = dict(Counter(x[2] for x in report["issues"]))
    failed = {issue[0] for issue in report["issues"]}
    failed_states = {(issue[0], issue[1]) for issue in report["issues"]}
    report["pathsPassed"] = len(jobs) - len(failed)
    report["statesPassed"] = sum(map(len, expected.values())) - len(failed_states)
    save(out / "report.json", report)
    print(len(jobs), "paths", sum(map(len, expected.values())), "states", report["byField"])
    return int(bool(report["issues"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("cli", "renderer", "reference"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--recheck", type=Path, help="verify an original capture without starting a host")
    raise SystemExit(main(**vars(parser.parse_args())))
