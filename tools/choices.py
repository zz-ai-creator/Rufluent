"""Compare the native choices with real pointer and keyboard states."""
import json
from pathlib import Path
import sys
from PIL import Image
from evidence import digest
import preview

cli,renderer = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
entry = Path("examples/choices/App.ruvue")
root = Path(".local/m10/choices")
ref = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Choices.ruvue"),Path("tools/choices.py"),Path("tools/preview.py"),Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("crates/rufluent/components/forms")/n for n in ("RCheckbox.ruvue","RRadio.ruvue")],
         *[Path("tools/reference")/n for n in ("choices.jsx","choices.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},
              version=ref["version"],browser=ref["browser"],cases={},issues=[])
actions = dict(rest=[],hover=[{"hover":"Read"}],press=[{"press":"Read"}],
               checked=[{"release":"Read"},{"pointerMove":[1,1]}],
               focus=[{"key":"Tab"},{"key":"Shift+Tab"}],enter=[{"key":"Enter"}],space=[{"key":"Space"}])
for name in ("select","repeat"):
    actions[name]=[{"hover":"Second"},{"press":"Second"},{"release":"Second"},{"pointerMove":[1,1]}]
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
        if node["role"]!=("Checkbox" if index in indices[:3] else "Radio") or node["checked"]!=row["checked"]:
            report["issues"].append([key,node["label"],node["role"],node["checked"]])
        for offset,part in zip((0,1,2+int(row["checked"])),("root","track","label")):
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
        for i,(idx,expected) in enumerate(zip(indices,states[state]["rows"],strict=True)):
            steps.append({"assertSemantics":dict(label=nodes[idx]["label"],role="Checkbox" if i<3 else "Radio",
                disabled=expected["disabled"],checked=expected["checked"],focused=expected["focused"])})
        steps.append({"screenshot":(root/f"{key}-{state}-{engine}.png").as_posix()})
    scenario = root/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    trace = run("test","--scenario",str(scenario))
    result["assertions"] = sum(s["action"]=="assertSemantics" and s["ok"] for s in trace["steps"])
    result["events"] = trace.get("events",[])
    observed = [[event["name"],event["args"]] for event in result["events"]]
    expected = [[name,[value]] for value in states["repeat"]["changes"] for name in ("update:modelValue","change")]
    if observed!=expected:
        report["issues"].append([key,"model",expected,observed])
    for state in actions:
        images = [Image.open(root/f"{key}-{state}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        samples = []
        for idx,row in zip(indices,states[state]["rows"],strict=True):
            t = row["track"]
            for name,x,y in (("border",t["x"]+8,t["y"]),("fill",t["x"]+8,t["y"]+2),
                             ("core",t["x"]+8,t["y"]+(scale-1)/scale)):
                a,b = [im.getpixel((int(x*scale),int(y*scale))) for im in images]
                samples.append([name,a,b])
                if name=="border" and scale==2 and nodes[idx]["role"]=="Radio":
                    # Retain fractional edge pixels separately only if both are
                    # mixtures of the same exact core stroke and canvas.
                    cores = [im.getpixel((int(x*scale),int(y*scale)+1)) for im in images]
                    backgrounds = [im.getpixel((0,0)) for im in images]
                    def mixture(pixel,core,bg):
                        lo,hi = 0,1
                        for v,c,u in zip(pixel,core,bg):
                            if c==u:
                                if v!=c:
                                    return False
                                continue
                            left,right = sorted((v-u+d)/(c-u) for d in (-0.5,0.5))
                            lo,hi = max(lo,left),min(hi,right)
                        return 0<lo<=hi<1
                    if a!=b and cores[0]==cores[1] and backgrounds[0]==backgrounds[1] and all(
                            mixture(v,c,g) for v,c,g in zip((a,b),cores,backgrounds)):
                        samples[-1][0]="curvedEdge"
                        continue
                if a!=b:
                    report["issues"].append([key,state,t["y"],name,a,b])
        result["states"][state]=dict(reference=states[state],samples=samples)
Path(f"catalog/choices-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(len(report["issues"]),report["issues"][:8])
sys.exit(int(bool(report["issues"])))
