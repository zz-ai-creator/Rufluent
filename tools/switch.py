"""Compare the native switch with real pointer and keyboard states."""
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
mode = sys.argv[4] if len(sys.argv)>4 else "default"
if engine not in ("quickjs", "v8") or mode not in ("default", "positions") or len(sys.argv)>5:
    raise SystemExit("Expected <cli> <renderer> [quickjs|v8] [default|positions]")
positions = mode == "positions"
entry = Path("examples/switch")/("Positions.ruvue" if positions else "App.ruvue")
root = Path("target/switch-positions" if positions else "target/switch")
ref = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Controlled.ruvue"),entry.with_name("Switches.ruvue"),Path("tools/switch.py"),Path("tools/preview.py"),Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("crates/rufluent/components/forms")/n for n in ("RLabel.ruvue","RSwitch.ruvue")],
         *[Path("tools/reference")/n for n in ("switch.jsx","switch.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},
              version=ref["version"],browser=ref["browser"],cases={},issues=[])
actions = dict(rest=[],hover=[{"hover":"Read"}],press=[{"press":"Read"}],
               checked=[{"release":"Read"},{"pointerMove":[1,1]}],
               focus=[{"key":"Tab"},{"key":"Shift+Tab"}],enter=[{"key":"Enter"}],space=[{"key":"Space"}])
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Incorrect reference")
for key,states in ref["cases"].items():
    entry = Path("examples/switch")/("Positions.ruvue" if positions else "App.ruvue")
    theme,ratio = key.split("-")
    scale = int(ratio)
    def run(action,*args):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data
    if not report["cases"]:
        smoke = root/f"smoke-{engine}.json"
        smoke.write_text(json.dumps([{"assertVisible":"Read"}]))
        run("test","--scenario",str(smoke))
    nodes = run("tree")["elements"]
    indices = [i for i,n in enumerate(nodes) if n["role"]=="Switch"]
    labels = [n["label"] for n in nodes if n["role"]=="Label"]
    if labels != [nodes[i]["label"] for i in indices] or len(indices)!=5:
        raise ValueError(("Unexpected switch captions",labels))
    result = report["cases"][key] = dict(geometry=[],states={})
    for index,row in zip(indices,states["rest"]["rows"],strict=True):
        node = nodes[index]
        if node["role"]!="Switch" or node["checked"]!=row["checked"]:
            report["issues"].append([key,node["label"],node["role"],node["checked"]])
        for offset,part in enumerate(("root","track","thumb","label")):
            a,b = row[part],nodes[index+offset]["bounds"]
            def edges(r):
                return r["x"],r["y"],r["x"]+r["width"],r["y"]+r["height"]
            error = max(abs(x-y) for x,y in zip(edges(a),edges(b)))
            result["geometry"].append(dict(part=part,reference=a,native=b,error=error))
            if error>1:
                report["issues"].append([key,node["label"],part,error])
    steps = []
    for state,commands in actions.items():
        web = root/f"{key}-{state}.png"
        if states[state]["hashes"]!=[digest(web)]*5:
            raise ValueError("Unstable Web frames")
        steps.extend(commands)
        # Browser capture waits for every finite transition to finish.
        steps.append({"advanceMs":200})
        for idx,expected in zip(indices,states[state]["rows"],strict=True):
            steps.append({"assertSemantics":dict(label=nodes[idx]["label"],role="Switch",
                disabled=expected["disabled"],checked=expected["checked"],focused=expected["focused"])})
        steps.append({"screenshot":(root/f"{key}-{state}-{engine}.png").as_posix()})
    scenario = root/f"{key}-{engine}.json"
    scenario.write_text(json.dumps(steps))
    trace = run("test","--scenario",str(scenario))
    (root/f"{key}-{engine}-trace.json").write_bytes(json.dumps(trace).encode())
    result["assertions"] = sum(s["action"]=="assertSemantics" and s["ok"] for s in trace["steps"])
    result["events"] = trace.get("events",[])
    observed = [event["args"][0] for event in result["events"] if event["name"]=="update:modelValue"]
    if observed!=states["space"]["changes"]:
        report["issues"].append([key,"model",states["space"]["changes"],observed])
    def check_events(events,changes):
        expected = [(name,[value]) for value in changes for name in ("update:modelValue","change")]
        actual = [(event["name"],event["args"]) for event in events]
        if actual != expected:
            report["issues"].append([key,entry.name,"events",expected,actual])
    check_events(result["events"],states["space"]["changes"])
    for state in actions:
        images = [Image.open(root/f"{key}-{state}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        samples = []
        for row in states[state]["rows"]:
            t,u = row["track"],row["thumb"]
            for name,x,y in (("border",t["x"]+t["width"]/2,t["y"]),
                             ("fill",t["x"]+t["width"]/2,t["y"]+t["height"]/2),
                             ("thumb",u["x"]+u["width"]/2,u["y"]+u["height"]/2)):
                a,b = [im.getpixel((int(x*scale),int(y*scale))) for im in images]
                samples.append([name,a,b])
                if a!=b:
                    report["issues"].append([key,state,t["y"],name,a,b])
        diff = ImageChops.difference(*images)
        changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
        if changed:
            report["issues"].append([key,state,"pixels",changed])
        result["states"][state]=dict(reference=states[state],samples=samples,changedPixels=changed)
    entry = entry.with_name("Controlled.ruvue")
    commands = []
    for label,expected in zip(("Local","Local","Rejected","Rejected"),ref["controlled"][key],strict=True):
        commands.append({"click":label})
        for name,value in zip(("Local","Rejected"),expected["values"],strict=True):
            commands.append({"assertSemantics":{"role":"Switch","label":name,"checked":value}})
    scenario = root/f"{key}-{engine}-controlled.json"
    scenario.write_bytes(json.dumps(commands).encode())
    data = run("test","--scenario",str(scenario))
    (root/f"{key}-{engine}-controlled-trace.json").write_bytes(json.dumps(data).encode())
    check_events(data["events"],ref["controlled"][key][-1]["changes"])
    result["controlled"] = data["events"]
(root/f"{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(len(report["issues"]),report["issues"][:8])
sys.exit(int(bool(report["issues"])))
