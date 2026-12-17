"""Compare grouped commands, headers and dividers."""
from pathlib import Path
import json
import sys
import re
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/menu-groups/App.ruvue")
root = Path(".local/m10/groups")
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Groups.ruvue"),Path("tools/groups.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
         *[Path("tools/reference")/n for n in ("groups.cjs","groups.jsx","stable.cjs","package-lock.json")]]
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
    states_out = {}
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        row = state["rows"][{"disabled":8,"send":7}.get(name,3)]
        pt = [int(row["x"]+row["width"]/2),int(row["y"]+row["height"]/2)]
        if name in ("disabled","send"):
            steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt}])
        elif name!="rest":
            steps.append({{"hover":"pointerMove","press":"pointerDown","release":"pointerUp"}[name]:pt})
        steps.append({"screenshot":(root/f"{key}-{name}-{engine}.png").as_posix()})
        data = run("test",steps)
        commands = [e["args"][0] for e in data["events"] if e["name"]=="command"]
        if state["commands"]!=commands:
            report["issues"].append([key,name,"commands"])
        images = [Image.open(root/f"{key}-{name}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        if any(im.size!=(256*scale,360*scale) for im in images):
            raise ValueError("Unexpected screenshot size")
        samples = []
        for i in (1,2,3,4,6,7,8):
            row = state["rows"][i]
            x,y,r,b = [int(v*scale) for v in edges(row)]
            boxes = [im.crop((x,y,r,b)) for im in images]
            if i==4:
                stroke = tuple(map(int,re.findall(r"\d+",row["stroke"])))
                colors = [box.getcolors(box.width*box.height) for box in boxes]
                samples.append(dict(stroke=colors))
                if any(c!=[(boxes[0].width*boxes[0].height,stroke)] for c in colors):
                    report["issues"].append([key,name,"divider"])
                continue
            fills = [box.getpixel((box.width-10*scale,box.height//2)) for box in boxes]
            ink = []
            for box,fill in zip(boxes,fills):
                region = box.crop((4*scale,4*scale,box.width//2,box.height-4*scale))
                ink.append(ImageChops.difference(region,Image.new("RGB",region.size,fill)).getbbox())
            samples.append(dict(text=row["text"],fills=fills,ink=ink))
            if fills[0]!=fills[1] or not all(ink) or max(abs(a-b) for a,b in zip(*ink))>scale:
                report["issues"].append([key,name,row["text"]])
        diff = ImageChops.difference(*images)
        states_out[name] = dict(reference=state,commands=commands,samples=samples,
            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
    nodes = run("tree")["elements"]
    geometry = []
    indices = [i for i,n in enumerate(nodes) if n["role"] in ("Group","MenuItem","Separator") or
               (i+1<len(nodes) and nodes[i+1]["text"] in ("Edit","Share"))]
    if len(indices)!=9 or len([n for n in nodes if n["role"]=="Menu"])!=1:
        raise ValueError([(n["role"],n["label"]) for n in nodes])
    for row,index in zip(states["rest"]["rows"],indices,strict=True):
        box = nodes[index]["bounds"]
        geometry.append(box)
        if max(abs(a-b) for a,b in zip(edges(row),edges(box)))>1:
            report["issues"].append([key,index,"geometry"])
    report["cases"][key] = dict(states=states_out,geometry=geometry)
Path(f"catalog/groups-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
