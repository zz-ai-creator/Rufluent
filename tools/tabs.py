"""Compare tab layout, selection lines, event order and keyboard traversal."""
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
root = Path("target/tabs")
ref = json.loads((root/"reference.json").read_text())
entry = Path("examples/tabs/App.ruvue")
files = [entry,entry.with_name("Tabs.ruvue"),Path("tools/tabs.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/n for n in ("RTheme.ruvue","navigation/RTab.ruvue","navigation/RTabList.ruvue")],
         *[Path("tools/reference")/n for n in ("tabs.cjs","tabs.jsx","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),browser=ref["browser"],version=ref["version"],
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected tabs reference")


def edges(b):
    return b["x"],b["y"],b["x"]+b["width"],b["y"]+b["height"]


def expected_events(changes):
    selected = ["home"]*4
    events = []
    for group,value in changes:
        if selected[group]!=value:
            events.append(["update:modelValue",[value]])
        selected[group]=value
        events.append(["tabSelect",[value]])
    return events


for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    def run(action,steps=None):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"]:
            msg = data["diagnostics"][0]["message"]
            if msg.startswith("Step "):
                return dict(failure=msg)
            raise RuntimeError(msg)
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete replay")
        return data
    states = case["states"]
    output = report["cases"][key] = dict(states={},geometry=[])
    steps = []
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable tabs reference")
        index = {"disabled":2,"vertical":13}.get(name,1)
        x,y,r,b = edges(state["rows"][index]["root"])
        point = [round((x+r)/2),round((y+b)/2)]
        if name in ("hover","disabled","vertical"):
            steps.append({"pointerMove":point})
        if name in ("press","repeat","disabled","vertical"):
            steps.append({"pointerDown":point})
        if name in ("release","repeat","disabled","vertical"):
            steps.append({"pointerUp":point})
        steps.append({"screenshot":(root/f"{key}-{name}-{engine}.png").as_posix()})
    pointer = run("test",steps)
    if "failure" in pointer:
        raise ValueError(pointer["failure"])
    output["pointer"] = pointer["events"]
    if [[e["name"],e["args"]] for e in pointer["events"]]!=expected_events(states["vertical"]["changes"]):
        report["issues"].append([key,"pointer"])
    nodes = run("tree")["elements"]
    output["lists"] = [n["label"] for n in nodes if n["role"]=="TabList"]
    if output["lists"]!=["medium","small","large","vertical"]:
        report["issues"].append([key,"lists"])
    orientations = [n["orientation"] for n in nodes if n["role"]=="TabList"]
    if orientations!=["horizontal"]*3+["vertical"]:
        report["issues"].append([key,"orientation",orientations])
    indices = [i for i,n in enumerate(nodes) if n["role"]=="Tab"]
    for i,row in zip(indices,states["rest"]["rows"],strict=True):
        node = nodes[i]
        selected = None if row["disabled"] else node["label"].startswith("Home ")
        if node["role"]!="Tab" or node["selected"]!=selected or node["disabled"]!=row["disabled"]:
            report["issues"].append([key,"role",node["label"],node["role"]])
        for tag,offset in (("root",0),("text",2)):
            box = nodes[i+offset]["layoutBounds"]
            delta = max(abs(x-y) for x,y in zip(edges(box),edges(row[tag])))
            output["geometry"].append(dict(label=node["label"],part=tag,actual=box,paint=nodes[i+offset]["bounds"],error=delta))
            if delta>1:
                report["issues"].append([key,"geometry",node["label"],tag,delta])
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable tab reference")
        images = [Image.open(root/f"{key}-{name}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        if any(im.size!=(360*scale,360*scale) for im in images):
            raise ValueError("Incorrect tab viewport")
        samples = []
        thickness = []
        for i,row in enumerate(state["rows"]):
            x,y,r,b = edges(row["root"])
            point = (round(x*scale),round((y+b)*scale/2)) if i>=12 else (round((x+r)*scale/2),round(b*scale)-1)
            pair = [im.getpixel(point) for im in images]
            samples.append(pair)
            widths = []
            for im in images:
                background = im.getpixel((0,0))
                width = 0
                for offset in range(5*scale):
                    tx,ty = point
                    if i>=12:
                        tx+=offset
                    else:
                        ty-=offset
                    if im.getpixel((tx,ty))==background:
                        break
                    width+=1
                widths.append(width/scale)
            thickness.append(widths)
            if widths[0]!=widths[1]:
                report["issues"].append([key,"thickness",name,i,widths])
            if pair[0]!=pair[1]:
                report["issues"].append([key,"line",name,i,pair])
        diff = ImageChops.difference(*images)
        output["states"][name] = dict(reference=state,samples=samples,thickness=thickness,
            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
        if diff.getbbox():
            report["issues"].append([key,"pixels",name,diff.getbbox()])
    steps = []
    for step in case["trace"]:
        steps.extend([{"key":step["action"]},{"assertFocused":nodes[indices[step["focused"]]]["label"]}])
    keyboard = run("test",steps)
    output["keyboard"] = dict(reference=case["trace"],failure=keyboard.get("failure"),events=keyboard.get("events",[]))
    if keyboard.get("failure") or [[e["name"],e["args"]] for e in keyboard["events"]]!=expected_events(case["trace"][-1]["changes"]):
        report["issues"].append([key,"keyboard",keyboard.get("failure")])
Path(f"target/tabs/{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),[i for i in report["issues"] if i[1] not in ("role","geometry")][:6])
sys.exit(int(bool(report["issues"])))
