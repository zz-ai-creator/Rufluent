"""Compare controlled display text, spin requests and raw ARIA state."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-units-")).resolve()
print(root, flush=True)
actions = ["Tab", "7 bags", "Enter", "ArrowUp", "noise", "Escape", "5 kg", "Tab",
           "9 px", "Enter", "12 px", "Escape", "11 px", "Tab", "7 m", "Enter", "ArrowUp", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "ArrowDown"]
jobs, references = [], {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        name = f"{theme}-{scale}"
        source = json.loads((reference / f"{name}.json").read_bytes())
        assert source["version"] == "9.75.0"
        states = source["states"]
        assert [s["action"] for s in states] == actions
        references[name] = states
        steps = []
        for action in actions:
            if action in ("Tab", "Shift+Tab", "Enter", "Escape", "ArrowUp", "ArrowDown"):
                steps.append({"key": action})
            else:
                steps.extend([{"key": "Control+a"}, {"type": action}])
            for label in ("Weight", "Fixed", "Local"):
                steps.append({"inspect": {"label": label, "role": "SpinButton"}})
            steps.append({"tree": True})
        path = root / f"{name}.json"
        path.write_text(json.dumps(steps))
        jobs.append(dict(id=name, theme=theme, scale=scale, scenario=str(path)))
matrix = root / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "examples/spins/src/Measurements.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                      capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for job, case in zip(jobs, data["cases"], strict=True):
    key, result = job["id"], case["result"]
    assert case["id"] == key
    steps = result["steps"]
    assert result["ok"] and all(s["ok"] for s in steps) and len(steps) == 117
    assert result["behavior"] == "rust" and not result["requiresVm"]
    snapshots = [s["elements"] for s in steps if s["action"] == "tree"]
    inputs = [s["semantics"] for s in steps if s["action"] == "inspect"]
    assert len(inputs) == 66
    rows = []
    for i, (expected, tree) in enumerate(zip(references[key], snapshots, strict=True)):
        text, = [n["text"] for n in tree if (n.get("text") or "").startswith("History ")]
        assert text.endswith(".")
        editors = {n["label"]: n["selection"]["display"] for n in tree if n.get("role") == "SpinButton"}
        actual = dict(action=actions[i], trace=text[8:-1], inputs=[
            dict(label=v["name"], focused=v["focused"], value=editors[v["name"]],
                 raw=v["ariaValueNow"], text=v["valueText"]) for v in inputs[3*i:3*i+3]])
        rows.append(actual)
        if actual != expected:
            report["issues"].append([key, i, actual, expected])
    report["cases"][key] = rows
    print(key, len(steps), len(report["issues"]))
(root / "report.json").write_text(json.dumps(report, indent=2))
raise SystemExit(int(bool(report["issues"])))
