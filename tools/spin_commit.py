"""Check the original text, numeric steps and parent response of a SpinButton."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

NAMES = ["Local", "Accepted", "Rejected", "Fixed"]
SEQUENCES = {
    "enter": (" 003.50 ", "Enter", "Enter", "Tab"),
    "blur": ("04.25", "Tab"),
    "escape": ("05.50", "Escape", "Tab"),
    "invalid": ("a:]", "Enter", "Tab"),
    "empty": ("", "Enter", "Tab"),
    "same": ("2", "Enter", "Tab"),
    "padded": ("02.00", "Enter", "Tab"),
    "prefix": (" 006.25 kg ", "Enter", "Tab"),
    "step": (None, "ArrowUp", "Enter", "Tab"),
    "same-display": ("2 kg", "Enter", "Tab"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(path, theme, scale):
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"]
    assert (data["theme"], data["scale"]) == (theme, scale)
    expected = [(n, k) for n in NAMES for k in SEQUENCES if n == "Fixed" or k != "same-display"]
    for case, (name, kind) in zip(data["cases"], expected, strict=True):
        assert case["name"] == name and case["sequence"] == kind
        draft, *keys = SEQUENCES[kind]
        actions = [{"focus": name}]
        if draft is not None:
            actions.append({"replace": draft})
        actions.extend({"key": key} for key in keys)
        for row, action in zip(case["rows"], actions, strict=True):
            assert row["action"] == action
            assert [x["name"] for x in row["inputs"]] == NAMES
            focus = (NAMES + ["Done"])[NAMES.index(name) + int(action.get("key") == "Tab")]
            assert row["active"] == focus
            for item in row["inputs"]:
                assert isinstance(item["raw"], str)
                if item["name"] == focus:
                    a, b = item["selection"]
                    assert 0 <= a <= b <= len(item["value"].encode("utf-16-le")) // 2
                else:
                    assert item["selection"] is None
        requests = [r for row in case["rows"] for r in row["requests"]]
        if kind in ("escape", "same"):
            assert requests == []
        elif kind == "step":
            assert requests == [dict(name=name, type="keydown", value=2.25, displayValue=None)]
        else:
            assert requests == [dict(name=name, type="blur" if kind == "blur" else "keydown",
                                     value=None, displayValue=draft)]
    return data["cases"]


def actions(case):
    steps = []
    for row in case["rows"]:
        action = row["action"]
        if "replace" in action:
            text = action["replace"]
            steps.extend([{"key": "Control+a"}, {"type": text} if text else {"key": "Backspace"}])
        else:
            steps.append(action)
        steps.append({"tree": True})
    return steps


def message(tree, prefix):
    item, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
    assert item.endswith(".")
    return item[len(prefix):-1]


def changes(text):
    if not text:
        return []
    assert text.endswith(";")
    values = []
    for entry in text[:-1].split(";"):
        name, edge, kind, payload = entry.split("|")
        assert name in NAMES and kind in ("N", "T")
        values.append(dict(name=name, type=edge,
                           displayValue=bytes.fromhex(payload).decode() if kind == "T" else None,
                           value=float(payload) if kind == "N" else None))
    return values


def observe(tree, history):
    active = [n["label"] for n in tree if n.get("focused")]
    fields = []
    for node in tree:
        if node.get("role") != "SpinButton":
            continue
        sel = node["selection"]
        extent = None
        if node["focused"]:
            # The fixture only uses ASCII. Focus by Tab can select the entire input.
            assert sel["display"].isascii()
            if sel["text"] == "":
                extent = [sel["caret"]] * 2
            elif sel["text"] == sel["display"] and sel["caret"] in (0, len(sel["text"])):
                extent = [0, len(sel["text"])]
            else:
                extent = sel
        fields.append(dict(name=node["label"], value=sel["display"], raw=node["ariaValueNow"], selection=extent))
    trace = message(tree, "Requests ")
    assert trace.startswith(history)
    return dict(active=active[0] if len(active) == 1 else active, bound=float(message(tree, "Bound ")),
                inputs=fields, requests=changes(trace[len(history):])), trace


def compare(case_id, baseline, steps, report):
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    history = ""
    observed = []
    for i, (tree, row) in enumerate(zip(trees, baseline["rows"], strict=True)):
        values, history = observe(tree, history)
        observed.append(values)
        for key, actual in values.items():
            if key == "inputs" and len(actual) == len(NAMES):
                for field, expected in zip(actual, row[key], strict=True):
                    for prop, value in field.items():
                        if value != expected[prop]:
                            report["issues"].append([case_id, i, expected["name"] + "." + prop, value, expected[prop]])
            elif actual != row[key]:
                report["issues"].append([case_id, i, key, actual, row[key]])
    report["cases"][case_id] = observed


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-commit-")).resolve()
    print(out, flush=True)
    mode = "static-rust" if args.release else "rust-view"
    report = dict(cli=digest(args.cli), execution=mode, references={}, cases={}, issues=[])
    jobs, records = [], []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            profile = f"{theme}-{scale}"
            src = args.reference / f"{profile}.json"
            report["references"][profile] = digest(src)
            for entry in reference(src, theme, scale):
                key = f"{profile}-{entry['name']}-{entry['sequence']}"
                path = out / f"{key}.json"
                path.write_text(json.dumps(actions(entry)), encoding="utf8")
                jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path)))
                records.append(entry)
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs), encoding="utf8")
    cmd = [args.cli, "test", "-p", "rufluent-spins", "examples/spins/src/Commit.rv",
           "--engine", "native", "--ruvis-path", args.renderer, "--matrix", matrix, "--json"]
    if args.release:
        cmd.append("--release")
    proc = subprocess.run(cmd, capture_output=True)
    (out / "trace.json").write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
    count = 0
    for job, run, record in zip(jobs, data["cases"], records, strict=True):
        result = run["result"]
        assert run["id"] == job["id"] and run["exitCode"] == 0 and result["ok"]
        assert result["execution"] == mode and result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == len(actions(record)) and all(s["ok"] for s in result["steps"])
        count += len(result["steps"])
        compare(job["id"], record, result["steps"], report)
    report["byField"] = dict(Counter(i[2] for i in report["issues"]))
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(len(jobs), "cases", count, "steps", sum(map(len, report["cases"].values())), "observations")
    print(len(report["issues"]), "differences", report["byField"])
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
