"""Check real Tab reentry and enabled commands after slot updates."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="toolbar-reentry-")).resolve()
print(out, flush=True)
jobs, states = [], {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0"
        rows = states[key] = web["states"]
        assert len(rows) == 22 and rows[0]["key"] is None
        assert rows[5]["commands"][1] == ["Paste", True]
        assert rows[13]["commands"] == [["Copy", False], ["Undo", False]]
        assert [rows[i]["focus"] for i in (3,6,9,14,17,21)] == ["Paste","Undo","Undo","Copy","Copy","Paste"]
        steps = []
        for row in rows:
            if row["key"]:
                steps.append({"key":row["key"]})
            steps.extend([{"advanceMs":50},{"tree":True}])
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps))
        jobs.append(dict(id=key, theme=theme, scale=scale, motion="reduce", scenario=str(path)))
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli,"test","-p","rufluent-toolbars","examples/toolbars/src/Reentry.rv",
                       "--engine","native","--ruvis-path",renderer,"--matrix",matrix,"--json"],capture_output=True)
(out/"trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0, str(data.get("diagnostics",out))[:300]
assert [case["id"] for case in data["cases"]] == list(states)
issues = []
for case in data["cases"]:
    key, result = case["id"], case["result"]
    assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"] and result["behavior"] == "rust"
    assert len(result["steps"]) == 65 and all(step["ok"] for step in result["steps"])
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    for i, (nodes, expected) in enumerate(zip(trees,states[key],strict=True)):
        buttons = sorted((n for n in nodes if n["role"]=="Button"),key=lambda n:n["template"])
        assert [n["label"] for n in buttons if n["label"] in ("Before","After")] == ["Before","After"]
        actual = dict(focus=[n["label"] for n in nodes if n["focused"]],
                      commands=[[n["label"],n["disabled"]] for n in buttons if n["label"] not in ("Before","After")])
        want = dict(focus=[expected["focus"]] if expected["focus"] else [],commands=expected["commands"])
        if actual != want:
            issues.append([key,i,actual,want])
(out/"report.json").write_text(json.dumps(dict(issues=issues,profiles=list(states),steps=260),indent=2))
print(len(issues),issues[:1])
sys.exit(int(bool(issues)))
