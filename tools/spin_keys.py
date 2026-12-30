"""Compare SpinButton key events at document bubble and after default actions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")

labels = {"quantity": "Quantity", "readonly": "Read only"}
keys = ["ArrowUp", "ArrowDown", "PageUp", "PageDown", "End", "ArrowUp", "Home", "ArrowDown", "Enter", "Escape"]
phases = ["keyDown", "keyUp"]


def load_reference(folder, job):
    source = json.loads((folder / (job["id"] + ".json")).read_bytes())
    assert source["version"] == "9.75.0" and source["browser"]
    assert source["theme"] == job["theme"] and source["scale"] == job["scale"]
    expected = [(label, key, phase.lower()) for label in labels.values() for key in keys for phase in phases]
    for row, (label, key, phase) in zip(source["rows"], expected, strict=True):
        event = row["event"]
        assert (event["target"], event["key"], event["phase"]) == (label, key, phase)
        assert event["active"] == row["after"]["active"] == label
        assert event["bubbles"] is True and event["cancelable"] is True
        assert event["prevented"] is (phase == "keydown" and label == "Quantity" and key in ("PageUp", "PageDown"))
        for stage in (event, row["after"]):
            a, b = stage["selection"]
            assert 0 <= a == b <= len(stage["value"]) and stage["value"].isascii()
    return source["rows"]


def read_trace(text):
    if not text:
        return 0, {}
    count, phase, key, target, bubbles, cancelable, prevented, value, active, a, b = text.split(":")
    assert {bubbles, cancelable, prevented} <= {"true", "false"}
    selection = None if (a, b) == ("~", "~") else [int(a), int(b)]
    return int(count), dict(phase=phase, key=key, target=labels.get(target, target),
                            bubbles=bubbles == "true", cancelable=cancelable == "true",
                            prevented=prevented == "true", value=value, active=labels.get(active, active),
                            selection=selection)


def compare(trees, reference, profile, issues):
    rows = []
    for index, (tree, expected) in enumerate(zip(trees, reference, strict=True)):
        text, = [node["text"] for node in tree if (node.get("text") or "").startswith("Document ")]
        assert text.endswith(".")
        count, event = read_trace(text[len("Document "):-1])
        if count != index + 1:
            issues.append([profile, index, "delivered", count, index + 1])
        focused = [n.get("label") for n in tree if n.get("focused")]
        editor, = [n for n in tree if n.get("role") == "SpinButton" and n.get("label") == expected["event"]["target"]]
        selection = editor["selection"]
        # The browser rows all have collapsed selections in ASCII editors.
        extent = [selection["caret"]] * 2 if selection["text"] == "" else selection
        actual = dict(event=event, after=dict(active=focused[0] if len(focused) == 1 else focused,
                                               value=selection["display"], selection=extent))
        rows.append(actual)
        for stage in ("event", "after"):
            for name, value in expected[stage].items():
                observed = actual[stage].get(name)
                if observed != value:
                    issues.append([profile, index, stage + "." + name, observed, value])
    return rows


def main():
    cli, renderer, reference = map(Path, sys.argv[1:])
    root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-keys-")).resolve()
    print(root, flush=True)
    actions = []
    for label in labels.values():
        actions.extend([{"focus": label}, {"key": "ArrowLeft"}])
        for key in keys:
            for phase in phases:
                actions.extend([{phase: key}, {"tree": True}])
    scenario = root / "scenario.json"
    scenario.write_text(json.dumps(actions))
    jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
            for theme in ("light", "dark") for scale in (1, 2)]
    references = {job["id"]: load_reference(reference, job) for job in jobs}
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "examples/spins/src/Keys.rv",
                           "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                          capture_output=True)
    (root / "trace.json").write_bytes(proc.stdout)
    (root / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str([case["result"].get("diagnostics") for case in data.get("cases", [])])[:500]
    report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
    for job, case in zip(jobs, data["cases"], strict=True):
        profile, result = job["id"], case["result"]
        assert case["id"] == profile and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == len(actions) and all(s["ok"] for s in result["steps"])
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        before = len(report["issues"])
        report["cases"][profile] = compare(trees, references[profile], profile, report["issues"])
        print(profile, len(actions), len(trees), len(report["issues"]) - before, flush=True)
    (root / "report.json").write_text(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
