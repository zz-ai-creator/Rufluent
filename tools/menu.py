"""Compare menu geometry, commands, focus and dismissal."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/menu/App.ruvue")
root = Path(".local/m10/menu")
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Commands.ruvue"),Path("tools/menu.py"),Path("crates/rufluent/components/RButton.ruvue"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
         *[Path("tools/reference")/n for n in ("menu.cjs","menu.jsx","stable.cjs","package-lock.json")]]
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
    output = report["cases"][key] = {}
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        if name in ("ArrowDown","ArrowUp","Escape"):
            steps.append({"key":name})
        elif name!="rest":
            target = "Actions" if name in ("reopen","outsideOpen") else name
            row = next(x for x in previous["rows"] if x["name"]==target)
            point = [round(row["x"]+row["width"]/2),round(row["y"]+row["height"]/2)]
            steps.extend([{"pointerMove":point},{"pointerDown":point},{"pointerUp":point},{"pointerMove":[350,350]}])
        previous = state
        path = root/f"{key}-{name}-{engine}.png"
        data = run("test",steps+[{"screenshot":path.as_posix()}])
        events = [e["args"][0] for e in data["events"] if e["name"] in ("openChange","command")]
        diff = ImageChops.difference(Image.open(path).convert("RGB"),Image.open(root/f"{key}-{name}.png").convert("RGB"))
        result = output[name] = dict(reference=state,events=events,checks=[],
            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
        if events!=state["events"]:
            report["issues"].append([key,name,"events"])
        focus = next((r["name"] for r in state["rows"] if r["focused"]),None)
        checks = [{"assertFocused":focus},{"assertVisible" if len(state["rows"])>2 else "assertHidden":"Copy"}]
        for row in state["rows"]:
            if row["name"]=="popup":
                continue
            checks.append({"assertBounds":dict(label=row["name"],tolerance=1,
                           **{k:row[k] for k in ("x","y","width","height")})})
        opened = len(state["rows"])>2
        checks.append({"assertSemantics":dict(label="Actions",role="Button",expanded=opened,hasPopup=True)})
        for row in state["rows"]:
            if row["role"]=="menuitem":
                checks.append({"assertSemantics":dict(label=row["name"],role="MenuItem",disabled=row["disabled"])})
        result["visual"] = {}
        images = [Image.open(f).convert("RGB") for f in (root/f"{key}-{name}.png",path)]
        if opened:
            popup = next(r for r in state["rows"] if r["name"]=="popup")
            for part,x,y in (("shadow",popup["x"]+popup["width"]//2,popup["y"]+popup["height"]+3),
                             ("firstEdge",popup["x"]+popup["width"]//2,popup["y"]+5)):
                pixels = [im.getpixel((int(x*scale),int(y*scale))) for im in images]
                result["visual"][part] = pixels
                if pixels[0]!=pixels[1]:
                    report["issues"].append([key,name,part])
            for option in (r for r in state["rows"] if r["role"]=="menuitem"):
                x,y,r,b = [int(v*scale) for v in edges(option)]
                for edge in range(1,2*scale+1):
                    for side,point in (("top",((x+r)//2,y-edge)),("left",(x-edge,(y+b)//2))):
                        part = f"{option['name']}-{side}-{edge}"
                        pair = [im.getpixel(point) for im in images]
                        result["visual"][part] = pair
                        if pair[0]!=pair[1]:
                            report["issues"].append([key,name,part])
        for row in state["rows"][:2]:
            x,y,r,b = [int(v*scale) for v in edges(row)]
            boxes = [im.crop((x+6*scale,y+4*scale,r-6*scale,b-4*scale)) for im in images]
            ink = [ImageChops.difference(c,Image.new("RGB",c.size,c.getpixel((0,0)))).getbbox() for c in boxes]
            result["visual"][row["name"]] = ink
            if not all(ink) or max(abs(a-b) for a,b in zip(*ink))>scale:
                report["issues"].append([key,name,row["name"]])
        pending = checks.copy()
        while pending:
            try:
                response = run("test",steps+pending)
                result["checks"].extend(dict(expected=c,failure=None) for c in pending)
                break
            except RuntimeError as err:
                diagnostics = err.args[0]
                if not isinstance(diagnostics,list) or not diagnostics or "step" not in diagnostics[0]:
                    raise
                index = diagnostics[0]["step"]-len(steps)-1
                if not 0<=index<len(pending):
                    raise
                result["checks"].extend(dict(expected=c,failure=None) for c in pending[:index])
                result["checks"].append(dict(expected=pending[index],failure=diagnostics[0]))
                report["issues"].append([key,name,pending[index]])
                pending = pending[index+1:]
Path(f"catalog/menu-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
