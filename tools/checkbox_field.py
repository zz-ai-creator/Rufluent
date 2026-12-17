"""Compare Field and Checkbox interaction against stable React states."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine,mode = sys.argv[1:]
if mode not in ("binary","mixed"):
    raise ValueError("Unknown checkbox state")
entry = Path("examples/checkbox-field")/("Mixed.ruvue" if mode=="mixed" else "App.ruvue")
root = Path(".local/m10")/mode
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Permissions.ruvue"),Path("tools/checkbox_field.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("crates/rufluent/components/forms")/n for n in ("RLabel.ruvue","RField.ruvue","RCheckbox.ruvue")],
         *[Path("tools/reference")/n for n in ("mixed.cjs","mixed.jsx","stable.cjs","package-lock.json")]]
report = dict(version=web["version"],browser=web["browser"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


for key,states in web["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    def run(action,steps=None):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete scenario")
        return data
    steps = []
    out = report["cases"][key] = {}
    names = ["Access","Locked","Large","Round"]
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        if name=="hover":
            steps.append({"hover":"Access"})
        elif name=="press":
            steps.append({"press":"Access"})
        elif name=="checked":
            steps.extend([{"release":"Access"},{"pointerMove":[1,1]}])
        elif name=="space":
            steps.append({"key":"Space"})
        elif name=="field":
            steps.append({"click":"Permissions"})
        elif name=="locked":
            box = state["rows"][1]
            pt = [round(box["x"]+box["width"]/2),round(box["y"]+box["height"]/2)]
            steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt}])
        path = root/f"{key}-{name}-{engine}.png"
        steps.append({"screenshot":path.as_posix()})
        data = run("test",steps)
        events = [[e["name"],e["args"]] for e in data["events"]]
        expected = [["update:mixed",[False]]] if mode=="mixed" and state["changes"] else []
        expected += [[event,[v]] for v in state["changes"] for event in ("update:modelValue","change")]
        if events!=expected:
            report["issues"].append([key,name,"events",events])
        images = [Image.open(file).convert("RGB") for file in (root/f"{key}-{name}.png",path)]
        if any(im.size!=(360*scale,360*scale) for im in images):
            raise ValueError("Incorrect viewport")
        if name=="rest":
            nodes = run("tree")["elements"]
            tracks = [nodes[i+1]["layoutBounds"] for i,n in enumerate(nodes) if n["role"]=="Checkbox"]
        comparisons = []
        semantics = []
        for label,row,track in zip(names,state["rows"],tracks,strict=True):
            delta = max(abs(a-b) for a,b in zip(edges(row),edges(track)))
            checks = []
            for im,box in zip(images,(row,track)):
                x,y,r,b = [round(v*scale) for v in edges(box)]
                checks.append([im.getpixel(((x+r)//2,y)),im.getpixel(((x+r)//2,(y+b)//2))])
            if delta>1 or checks[0]!=checks[1]:
                report["issues"].append([key,name,label,delta,checks])
            comparisons.append(dict(box=track,error=delta,colors=checks))
            semantics.append({"assertSemantics":dict(label=label,role="Checkbox",disabled=row["disabled"],
                         focused=row["focused"],checked=row["checked"])})
        steps.extend(semantics)
        diff = ImageChops.difference(*images)
        out[name] = dict(reference=state,semantics=semantics,events=events,comparisons=comparisons,
                         changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
    run("test",steps)
Path(f"catalog/checkbox-{mode}-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,mode,len(report["issues"]),report["issues"][:3])
sys.exit(int(bool(report["issues"])))
