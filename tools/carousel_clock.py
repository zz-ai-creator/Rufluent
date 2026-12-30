"""Replay the captured browser clock without inserting extra frames between deadlines."""
import json
from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, root = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="carousel-clock-native-")).resolve()
print(out, flush=True)
jobs, expected = [], {}
actions = [128, "Tab", "Tab", "Space", 3999, 1, 3999, 1, [120, 150], 4500, [420, 400], 3999, 1, "Enter", 4100]
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((root/f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0"
        states = expected[key] = web["states"]
        assert [s["action"] for s in states] == actions
        steps = []
        for action in actions:
            kind = {str:"key", int:"advanceMs", list:"pointerMove"}[type(action)]
            steps.extend([{kind:action}, {"tree":True}])
        path = out/f"{key}.json"
        path.write_text(json.dumps(steps))
        jobs.append(dict(id=key,scale=scale,theme=theme,motion="reduce",scenario=str(path)))
matrix = out/"jobs.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli,"test","-p","rufluent-carousel","examples/carousel/src/Autoplay.rv","--ruvis-path",
                       renderer,"--engine","native","--matrix",matrix,"--json"],capture_output=True)
(out/"trace.json").write_bytes(proc.stdout)
assert proc.returncode == 0
cases = json.loads(proc.stdout)["cases"]
assert [c["id"] for c in cases] == list(expected)
report = {"cli":hashlib.sha256(cli.read_bytes()).hexdigest(),"issues":[],"states":{}}
for c in cases:
    key, r = c["id"], c["result"]
    assert r["ok"] and not r["requiresVm"] and r["behavior"]=="rust" and len(r["steps"]) == 30
    rows = report["states"][key] = []
    for i,(tree,web) in enumerate(zip(r["steps"][1::2],expected[key],strict=True)):
        nodes = tree["elements"]
        button, = [n for n in nodes if n["label"]=="Rotate" and n["role"]=="Button"]
        text, = [n["label"] for n in nodes if (n["label"] or "").startswith("History ")]
        focus = [n["label"] for n in nodes if n["focused"]]
        assert len(focus)<=1
        row = dict(history=text,action=actions[i],focus=focus[0] if focus else None,pressed=str(button["ariaPressed"]).lower())
        rows.append(row)
        if row!=web:
            report["issues"].append([key,i,row,web])
(out/"report.json").write_text(json.dumps(report,indent=2))
print(len(report["issues"]),report["issues"][:1])
sys.exit(int(bool(report["issues"])))
