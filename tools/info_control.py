"""Replay InfoButton controlled and initially open states against Fluent React."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import ruvis_pin

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, reference = map(Path, sys.argv[1:])
env = ruvis_pin.environment(renderer)
out = Path(tempfile.mkdtemp(dir="target/rust",prefix="info-control-")).resolve()
print(out,flush=True)
points = {"Details":[52,132], "Locked":[96,132], "Allow":[176,136], "External":[292,136]}
report = {"issues":[], "cases":{}}
for mode in ("controlled","initial"):
    jobs = []
    expected = {}
    for theme in ("light","dark"):
        for scale in (1,2):
            key = f"{mode}-{theme}-{scale}"
            web = json.loads((reference/f"{key}.json").read_bytes())
            assert web["version"] == "9.75.0"
            states = expected[key] = web["states"]
            assert len(states) == (16 if mode=="controlled" else 8)
            steps = []
            for s in states:
                a = s["action"]
                if a == "Locked":
                    steps.extend({event:points[a]} for event in ("pointerMove","pointerDown","pointerUp"))
                elif a in points:
                    steps.append({"clickAt":points[a]})
                elif a != "start":
                    steps.append({"key":a})
                steps.extend([{"advanceMs":32},{"tree":True}])
            path = out/f"{key}.json"
            path.write_text(json.dumps(steps,indent=2))
            jobs.append(dict(id=key,scenario=str(path),theme=theme,scale=scale,motion="reduce"))
    matrix = out/f"{mode}.json"
    matrix.write_text(json.dumps(jobs,indent=2))
    proc = subprocess.run([cli,"test","-p","rufluent-info",f"examples/info/src/{mode.title()}.rv",
                           "--engine","native","--matrix",matrix,*ruvis_pin.renderer_args(renderer),"--json"],capture_output=True, env=env)
    (out/f"{mode}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert [j["id"] for j in jobs] == [c["id"] for c in data["cases"]]
    ruvis_pin.record_hosts(data, renderer, env, out / f"{mode}.pin.json", out / f"{mode}.trace.json")
    for case in data["cases"]:
        key = case["id"]
        result = case["result"]
        assert not result["requiresVm"] and result["behavior"]=="rust"
        if not result["ok"] or case["exitCode"]:
            report["issues"].append([key,result["diagnostics"]])
            continue
        steps = result["steps"]
        assert all(step["ok"] for step in steps)
        report["cases"][key] = len(steps)
        trees = [step["elements"] for step in steps if step["action"]=="tree"]
        for i,(nodes,state) in enumerate(zip(trees,expected[key],strict=True)):
            details, = [n for n in nodes if n["role"]=="Button" and n["label"]=="Details"]
            locked, = [n for n in nodes if n["role"]=="Button" and n["label"]=="Locked"]
            assert locked["disabled"] and not locked["expanded"]
            notes = [n for n in nodes if n["role"]=="Note"]
            focused = [[n["role"].lower(),n["label"] or ""] for n in nodes if n["focused"]]
            log, = [n["label"] for n in nodes if (n["label"] or "").startswith("Log ")]
            actual = [details["expanded"],len(notes),focused,log]
            wanted = [state["expanded"],int(state["expanded"]),[state["focus"]] if state["focus"] else [],state["log"]]
            if actual != wanted:
                report["issues"].append([key,i,actual,wanted])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(mode,len(report["issues"]),flush=True)
    assert proc.returncode==0 or report["issues"]
sys.exit(int(bool(report["issues"])))
