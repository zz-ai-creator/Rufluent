"""Compare selectable menu item geometry, checked groups and activation order."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/menu-choices/App.ruvue")
root = Path(".local/m10/menu-choices")
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Choices.ruvue"),Path("tools/menu_choices.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
         *[Path("tools/reference")/n for n in ("menu-choices.cjs","menu-choices.jsx","stable.cjs","package-lock.json")]]
report = dict(version=web["version"],browser=web["browser"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


for key,states in web["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    def run(action,steps=None,check=False):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            if check and data.get("steps") and len(data["steps"])==len(steps) and not data["steps"][-1]["ok"]:
                return dict(data["steps"][-1],diagnostics=data["diagnostics"])
            raise RuntimeError(data["diagnostics"])
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete scenario")
        return data
    steps = []
    out = report["cases"][key] = {}
    for action,state in states.items():
        web_file = root/f"{key}-{action}.png"
        if state["hashes"]!=[digest(web_file)]*5:
            raise ValueError("Unstable frames")
        rows = state["rows"]
        if action in ("enter","space"):
            steps.append({"key":action.title()})
        elif action!="rest":
            target = {"clearGrid":"Grid","repeat":"Date"}.get(action,action)
            rect = next(row["root"] for row in rows if row["label"]==target)
            pt = [round(rect["x"]+rect["width"]/2),round(rect["y"]+rect["height"]/2)]
            steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt},{"pointerMove":[1,1]}])
        native = root/f"{key}-{action}-{engine}.png"
        inspect = [{"inspect":row["label"]} for row in rows]
        data = run("test",steps+inspect+[{"screenshot":native.as_posix()}])
        events = [e["args"] if e["name"]=="checkedValueChange" else e["args"][0] for e in data["events"]]
        if events!=state["events"]:
            report["issues"].append([key,action,"events"])
        images = [Image.open(f).convert("RGB") for f in (web_file,native)]
        details = []
        for row,node in zip(rows,data["steps"][-7:-1],strict=True):
            role = {"menuitemcheckbox":"MenuItemCheckbox","menuitemradio":"MenuItemRadio"}[row["role"]]
            sem = node["semantics"]
            actual = [sem[k] for k in ("role","checked","disabled","focused")]
            if actual!=[role,row["checked"],row["disabled"],row["focused"]]:
                report["issues"].append([key,action,row["label"],"semantics",actual])
            delta = max(abs(a-b) for a,b in zip(edges(row["root"]),edges(node["bounds"])))
            x,y,r,b = [round(v*scale) for v in edges(row["mark"])]
            marks = []
            for im in images:
                crop = im.crop((x,y,r,b))
                bg = Image.new("RGB",crop.size,im.getpixel((0,0)))
                marks.append(ImageChops.difference(crop,bg).getbbox())
            if delta>1 or bool(marks[0])!=bool(marks[1]) or (all(marks) and max(abs(a-b) for a,b in zip(*marks))>scale):
                report["issues"].append([key,action,row["label"],"geometry",delta,marks])
            details.append(dict(semantics=actual,box=node["bounds"],error=delta,marks=marks))
        diff = ImageChops.difference(*images)
        out[action] = dict(reference=state,events=events,items=details,
                           changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
Path(f"catalog/menu-choices-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:4])
sys.exit(int(bool(report["issues"])))
