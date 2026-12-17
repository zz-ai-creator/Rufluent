"""Compare the native switch with real pointer and keyboard states."""
import json
from pathlib import Path
import sys
from PIL import Image
from evidence import digest
import preview

cli,renderer = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
entry = Path("examples/switch/App.ruvue")
root = Path(".local/m10/switch")
ref = json.loads((root/"reference.json").read_text())
files = [entry,Path("tools/switch.py"),Path("tools/preview.py"),Path("crates/rufluent/components/RTheme.ruvue"),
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
        smoke = root/"smoke.json"
        smoke.write_text(json.dumps([{"assertVisible":"Read"}]))
        run("test","--scenario",str(smoke))
    nodes = run("tree")["elements"]
    indices = [i for i,n in enumerate(nodes) if n["role"]]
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
        for idx,expected in zip(indices,states[state]["rows"],strict=True):
            steps.append({"assertSemantics":dict(label=nodes[idx]["label"],role="Switch",
                disabled=expected["disabled"],checked=expected["checked"],focused=expected["focused"])})
        steps.append({"screenshot":(root/f"{key}-{state}-{engine}.png").as_posix()})
    scenario = root/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    trace = run("test","--scenario",str(scenario))
    result["assertions"] = sum(s["action"]=="assertSemantics" and s["ok"] for s in trace["steps"])
    result["events"] = trace.get("events",[])
    observed = [event["args"][0] for event in result["events"] if event["name"]=="update:modelValue"]
    if observed!=states["space"]["changes"]:
        report["issues"].append([key,"model",states["space"]["changes"],observed])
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
        result["states"][state]=dict(reference=states[state],samples=samples)
Path(f"catalog/switch-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(len(report["issues"]),report["issues"][:8])
sys.exit(int(bool(report["issues"])))
