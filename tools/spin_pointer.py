"""Check controlled requests when changing directions or switching input methods."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
source = json.loads((reference / "cases.json").read_bytes())
assert source["version"] == "9.75.0" and len(source["cases"]) == 5
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-pointer-")).resolve()
print(root, flush=True)
matrix = []
for i, case in enumerate(source["cases"]):
    steps = []
    for action in case["seq"]:
        if action in ("up", "down"):
            steps.extend({event: case["points"][action]} for event in ("pointerMove", "pointerDown", "pointerUp"))
        else:
            steps.extend([{"focus": "Rejected"}, {"key": action}])
        steps.extend([{"advanceMs": 50}, {"inspect": "Rejected"}, {"tree": True}])
    path = root / f"case{i}.json"
    path.write_text(json.dumps(steps))
    matrix.append(dict(id=str(i), theme="light", scale=1, scenario=str(path)))
file = root / "matrix.json"
file.write_text(json.dumps(matrix, indent=2))
proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "--engine", "native",
                       "--ruvis-path", renderer, "--matrix", file, "--json"], capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert not proc.returncode and data["ok"], str(data.get("diagnostics"))[:500]
issues = []
observed = {}
for run, job, case in zip(data["cases"], matrix, source["cases"], strict=True):
    result = run["result"]
    assert run["id"] == job["id"] and result["ok"] and result["behavior"] == "rust"
    assert not result["requiresVm"] and all(s["ok"] for s in result["steps"])
    assert len(result["steps"]) == sum(6 if a in ("up", "down") else 5 for a in case["seq"])
    samples = [s["semantics"] for s in result["steps"] if s["action"] == "inspect"]
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    observed[job["id"]] = []
    for j, (row, sem, elements) in enumerate(zip(case["result"], samples, trees, strict=True)):
        trace, = [e["text"] for e in elements if (e.get("text") or "").startswith("Trace ")]
        assert trace.endswith(",|end")
        names = [e["label"] for e in elements if e.get("focused")]
        assert len(names) <= 1
        actual = dict(value=sem["value"], requests=[float(x) for x in trace[6:-5].split(",")],
                      focus=names[0] if names else None)
        observed[job["id"]].append(actual)
        if actual != row:
            issues.append([job["id"], j, actual, row])
    print(job["id"], len(result["steps"]), len(issues))
(root / "report.json").write_text(json.dumps(dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), cases=observed, issues=issues), indent=2))
sys.exit(int(bool(issues)))
