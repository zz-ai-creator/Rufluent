"""Compare numeric steps, rejected edits and model replacement with React SpinButton."""
import json
from pathlib import Path
import sys
import preview
from evidence import digest

cli, renderer, engine = sys.argv[1:]
entry = Path("examples/spin-button/Controlled.ruvue")
root = Path("target/spin-checks")
root.mkdir(exist_ok=True, parents=True)
web = json.loads(Path("target/spin-button-react.json").read_bytes())
assert web["version"]=="9.75.0" and set(web["cases"])=={"light-1","light-2","dark-1","dark-2"}
report = dict(engine=engine,cli=digest(Path(cli)),cases={},issues=[])
for key,ref in web["cases"].items():
    steps, checks = [], []
    trace = ref["controlled"]
    assert len(trace)==11
    for row in trace:
        action = row["action"]
        if action in ("Restore","Accepted"):
            steps.append({"click":action})
        elif "." in action:
            steps.extend([{"key":"Control+a"},{"type":action}])
        else:
            steps.append({"key":action})
        for field in row["inputs"]:
            checks.append((len(steps),field))
            steps.append({"inspect":field["name"]})
    scenario = root/f"controlled-{engine}-{key}.json"
    scenario.write_bytes(json.dumps(steps).encode())
    theme, scale = key.split("-")
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
           "--theme",theme,"--scale",scale,"--engine",engine,"--json","--scenario",str(scenario)]
    result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    scenario.with_suffix(".trace.json").write_bytes(result.stdout.encode())
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["engine"]!=engine or len(data["steps"])!=len(steps):
        raise RuntimeError(data.get("diagnostics"))
    for n,expected in checks:
        step = data["steps"][n]
        sem = step["semantics"]
        actual = dict(name=sem["name"],value=step["selection"]["display"],now=sem["valueNow"],focused=sem["focused"])
        if sem["role"]!="SpinButton" or sem["value"]!=actual["value"] or sem["accessibilityHidden"]:
            raise ValueError(sem)
        for attr,value in expected.items():
            if actual[attr]!=value:
                report["issues"].append([key,n,expected["name"],attr,value,actual[attr]])
    events = []
    for event in trace[-1]["events"]:
        if "value" in event:
            events.extend([[event["label"],name,event["value"]] for name in ("update:modelValue","change")])
        else:
            events.append([event["label"],"displayChange",event["displayValue"]])
    sites = {}
    for position, (label,name,val) in enumerate(events):
        event = data["events"][position]
        if (event["site"]!=sites.setdefault(label,event["site"]) or event["name"]!=name
                or event["args"]!=[val] or event["sequence"]!=position+1):
            raise ValueError((position,event))
    if len(sites)!=2 or len(set(sites.values()))!=2 or len(events)!=len(data["events"]):
        raise ValueError(data["events"])
    report["cases"][key] = dict(steps=len(steps),events=events)
(root/f"controlled-{engine}.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(bool(report["issues"]))
