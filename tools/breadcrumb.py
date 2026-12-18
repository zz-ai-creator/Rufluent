"""Compare breadcrumb geometry, activation, focus and divider ink."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/breadcrumb/App.ruvue")
root = Path("target/breadcrumb")
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Trails.ruvue"),Path("tools/breadcrumb.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/navigation").glob("RBreadcrumb*.ruvue")),
         *[Path("tools/reference")/n for n in ("breadcrumb.cjs","breadcrumb.jsx","stable.cjs","package-lock.json")]]
report = dict(version=web["version"],browser=web["browser"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


def arrow(im,box,scale):
    x,y,r,b = [round(v*scale) for v in edges(box)]
    crop = im.crop((x,y,r,b))
    mask = ImageChops.difference(crop,Image.new("RGB",crop.size,im.getpixel((0,0)))).convert("L")
    coords = [(i,j) for i in range(mask.width) for j in range(mask.height) if mask.getpixel((i,j))>32]
    def mean(center):
        xs = [i for i,j in coords if (abs((j+0.5)/mask.height-0.5)<0.125)==center]
        return sum(xs)/len(xs)
    return "right" if mean(True)>mean(False) else "left"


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
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        if name in ("hover","press","release"):
            steps.append({name:"Files 0"})
        if name=="current":
            steps.extend([{"hover":"Draft 0"},{"press":"Draft 0"},{"release":"Draft 0"}])
        if name=="tab":
            steps.append({"pointerMove":[1,1]})
        if name in ("tab","enter","space","next"):
            steps.append({"key":"Tab" if name=="next" else name.title()})
        steps.append({"assertFocused":state["focus"]})
        steps.append({"screenshot":(root/f"{key}-{name}-{engine}.png").as_posix()})
    data = run("test",steps)
    nodes = run("tree")["elements"]
    lists = states["rest"]["lists"]
    for role,count in (("Navigation",len(lists)),("List",len(lists)),("ListItem",sum(x["items"] for x in lists))):
        visible = [node for node in nodes if node["role"]==role and not node["accessibilityHidden"]]
        if len(visible)!=count or (role=="Navigation" and [node["label"] for node in visible]!=[x["name"] for x in lists]):
            report["issues"].append([key,"structure",role,count,len(visible)])
    indices = [i for i,n in enumerate(nodes) if n["role"]=="Button"]
    if len(indices)!=12:
        raise ValueError("Missing buttons")
    output = report["cases"][key] = dict(events=data["events"],states={},geometry=[],arrows=[])
    if [(e["name"],e["args"]) for e in data["events"]]!=[("pressed",[label.split()[0]]) for label in states["next"]["events"]]:
        report["issues"].append([key,"activation"])
    for name,state in states.items():
        images = [Image.open(root/f"{key}-{name}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        samples = []
        for i,row in enumerate(state["rows"]):
            if row["label"]:
                x,y,r,b = edges(row)
                pair = [im.getpixel((round((x+4)*scale),round((y+b)*scale/2))) for im in images]
                samples.append(pair)
                if pair[0]!=pair[1]:
                    report["issues"].append([key,"background",name,i,pair])
            if name!="rest":
                continue
            idx = indices[(i//5)*3+(i%5)//2]
            if row["label"]:
                if nodes[idx]["current"]!=row["current"] or nodes[idx]["disabled"]!=(row["disabled"]=="true"):
                    report["issues"].append([key,"current",i,nodes[idx]["current"],nodes[idx]["disabled"]])
                if nodes[idx]["label"]!=row["label"]:
                    raise ValueError("Button name or order mismatch")
            else:
                idx+=2
                if nodes[idx]["accessibilityHidden"]!=(row["hidden"]=="true"):
                    report["issues"].append([key,"divider",i])
                directions = [arrow(images[0],row,scale),arrow(images[1],nodes[idx]["bounds"],scale)]
                output["arrows"].append(directions)
                if directions[0]!=directions[1]:
                    report["issues"].append([key,"direction",i,directions])
            actual = nodes[idx]["layoutBounds"]
            delta = max(abs(a-b) for a,b in zip(edges(actual),edges(row)))
            output["geometry"].append(dict(actual=actual,paint=nodes[idx]["bounds"],error=delta))
            if delta>1:
                report["issues"].append([key,"geometry",i,delta])
        diff = ImageChops.difference(*images)
        if diff.getbbox():
            report["issues"].append([key,"pixels",name,diff.getbbox()])
        output["states"][name] = dict(reference=state,samples=samples,
            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
Path(f"target/breadcrumb-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
