"""Replay the pinned React SpinButton traces and record semantic gaps separately."""
import json
import os
from pathlib import Path
import subprocess
import sys

from evidence import digest


def scenario(case):
    steps = [{"inspect": row["label"]} for row in case["rows"]]
    for row in case["trace"]:
        steps.extend([{"key": row["key"]}, {"inspect": "Amount"}, {"assertFocused": row["focus"]}])
    for row in case["edits"]:
        steps.extend([{"click": "Amount"}, {"key": "Control+a"}, {"type": row["text"]},
                      {"key": row["finish"]}, {"inspect": "Amount"}])
    return steps


def compare(data, case):
    steps = data["steps"]
    if not data["ok"] or data["diagnostics"] or not all(s["ok"] for s in steps):
        raise ValueError(data["diagnostics"])
    if [s["action"] for s in steps] != [next(iter(s)) for s in scenario(case)]:
        raise ValueError("Incomplete SpinButton replay")
    issues = []
    for row, step in zip(case["rows"], steps):
        sem = step["semantics"]
        for key, actual, expected in [
            ("valueMin", sem["valueMin"], row.get("min")),
            ("valueMax", sem["valueMax"], row.get("max")),
            ("valueNow", sem["valueNow"], float(row["value"])),
            ("role", sem["role"].lower(), row["role"]),
            ("editor", step["bounds"], row["editor"]),
            ("value", sem["value"], row["value"]),
            ("disabled", sem["disabled"], row.get("disabled", False)),
            ("readOnly", sem["readOnly"], row.get("readOnly", False)),
        ]:
            if actual != expected:
                issues.append([row["label"], key, actual, expected])
    values = [s["selection"]["display"] for s in steps[len(case["rows"]):] if s["action"] == "inspect"]
    expected = [row["value"] for row in case["trace"] + case["edits"]]
    if values != expected:
        issues.append(["Amount", "trace", values, expected])
    events = [[e["sequence"], e["name"], e["args"]] for e in data["events"]]
    wanted = [[i, "change" if "value" in e else "displayChange",
               [e.get("value", e.get("displayValue"))]]
              for i, e in enumerate(case["edits"][-1]["events"], 1)]
    if events != wanted:
        issues.append(["Amount", "events", events, wanted])
    return dict(values=values, events=events, issues=issues)


def main(cli, renderer):
    reference = Path("target/spin-button-react.json")
    entry = Path("examples/spin-button/App.ruvue")
    web = json.loads(reference.read_bytes())
    assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
    inputs = [reference, entry, Path(__file__).relative_to(Path.cwd()),
              Path("crates/rufluent/components/forms/RSpinButton.ruvue"),
              Path("crates/rufluent/components/RTheme.ruvue"),
              Path("tools/reference/spin-button.cjs"), Path("tools/reference/spin-button.jsx")]
    report = dict(cliSha256=digest(Path(cli)), sources={p.as_posix(): digest(p) for p in inputs}, cases={})
    root = Path("target/spin-checks")
    root.mkdir(parents=True, exist_ok=True)
    for engine in ("quickjs", "v8"):
        for key, case in web["cases"].items():
            assert len(case["rows"]) == 9 and len(case["trace"]) == 11 and len(case["edits"]) == 4
            theme, scale = key.split("-")
            name = engine + "-" + key
            path = root / (name + ".json")
            path.write_bytes(json.dumps(scenario(case)).encode())
            cmd = [cli, "test", str(entry), "--backend", "ruvis", "--ruvis-path", renderer,
                   "--engine", engine, "--theme", theme, "--scale", scale,
                   "--scenario", str(path.resolve()), "--json"]
            result = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=180, env={**os.environ, "CARGO_NET_OFFLINE":"true"})
            (root / (name + "-result.json")).write_bytes(result.stdout.encode())
            data = json.loads(result.stdout)
            if result.returncode or data["engine"] != engine:
                raise RuntimeError(data["diagnostics"])
            record = compare(data, case)
            record["binary"] = digest(Path(data["executable"]))
            report["cases"][name] = record
            print(name, len(record["issues"]), "differences", flush=True)
    Path("target/spin-button-native.json").write_bytes((json.dumps(report, indent=2)+"\n").encode())
    return int(any(case["issues"] for case in report["cases"].values()))


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
