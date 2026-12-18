"""Compare accordion panels, activation, focus and expansion glyphs."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:4]
if sys.argv[4:] not in ([],["multiple"]):
    raise ValueError("Expected optional multiple mode")
multiple = bool(sys.argv[4:])
suffix = "-multiple" if multiple else ""
entry = Path("examples/accordion")/("Multiple.ruvue" if multiple else "App.ruvue")
root = Path("target/accordion"+suffix)
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Sections.ruvue"),Path("tools/accordion.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/disclosure").glob("RAccordion*.ruvue")),
         *[Path("tools/reference")/n for n in ("accordion.cjs","accordion.jsx","stable.cjs","package-lock.json")]]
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
    panels = {row["content"] for state in states.values() for row in state["rows"] if row.get("content")}
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        target = {"open":0,"two":1,"closeFirst":0,"keepSecond":1,"account":3,"display":4,"closeDisplay":4,"closeAccount":3,"repeat":0,"switch":1,"disabled":2,"collapse":3,"expand":4}.get(name)
        if target is not None:
            box = states[previous]["rows"][target]["root"]
            point = [round(box["x"]+box["width"]/2),round(box["y"]+box["height"]/2)]
            steps.extend([{"pointerMove":point},{"pointerDown":point},{"pointerUp":point},{"pointerMove":[1,1]}])
        if name in ("tab","space","enter"):
            steps.append({"key":"Shift+Tab" if name=="tab" else name.title()})
        steps.append({"advanceMs":200})
        previous = name
        active = [row["name"] for row in state["rows"] if row["focused"]]
        steps.append({"assertFocused":active[0] if active else None})
        visible = {row["content"] for row in state["rows"] if row.get("content")}
        for text in sorted(panels):
            steps.append({"assertVisible" if text in visible else "assertHidden":text})
        for row in state["rows"]:
            steps.append({"assertSemantics":dict(label=row["name"],role="Button",expanded=row["expanded"],disabled=row["disabled"] or row["ariaDisabled"],controls=row["controls"])})
            steps.append({"assertBounds":dict(label=row["name"],tolerance=1,
                          **{k:row["root"][k] for k in ("x","y","width","height")})})
        steps.append({"screenshot":(root/f"{key}-{name}-{engine}.png").as_posix()})
    data = run("test",steps)
    nodes = run("tree")["elements"]
    output = report["cases"][key] = dict(events=data["events"],states={},geometry=[],steps=len(data["steps"]))
    expected = []
    for group,value,opened in states["closeAccount" if multiple else "enter"]["events"]:
        expected.extend([["update:modelValue",[opened]],["update:"+group,[opened]],["toggle",[value,opened]]])
    if [[e["name"],e["args"]] for e in data["events"]]!=expected:
        report["issues"].append([key,"activation"])
    for row in states["rest"]["rows"]:
        i, = [i for i,n in enumerate(nodes) if n["role"]=="Button" and n["label"]==row["name"]]
        if nodes[i]["expanded"]!=row["expanded"]:
            report["issues"].append([key,"expanded",row["name"]])
        for part,index in (("root",i),("icon",i+1),("panel",i+6)):
            if not row[part]:
                continue
            actual = nodes[index]["layoutBounds"]
            delta = max(abs(a-b) for a,b in zip(edges(actual),edges(row[part])))
            output["geometry"].append(dict(actual=actual,paint=nodes[index]["bounds"],part=part,error=delta))
            if delta>1:
                report["issues"].append([key,"geometry",part,delta])
    for name,state in states.items():
        images = [Image.open(root/f"{key}-{name}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        icons = []
        for row in state["rows"]:
            box = tuple(round(v*scale) for v in edges(row["icon"]))
            def glyph(im):
                crop = im.crop(box)
                mask = ImageChops.difference(crop,Image.new("RGB",crop.size,im.getpixel((0,0)))).convert("L")
                bounds = mask.getbbox()
                if not bounds:
                    raise ValueError("Missing chevron")
                return dict(bounds=bounds,peak=mask.getextrema()[1],
                            above32=mask.point(lambda x:255 if x>32 else 0).getbbox())
            a,b = map(glyph,images)
            icons.append([a,b])
            if bool(a["above32"])!=bool(b["above32"]):
                report["issues"].append([key,"coverage",name,row["name"],a["peak"],b["peak"]])
            if max(abs(x-y) for x,y in zip(a["bounds"],b["bounds"]))>scale:
                report["issues"].append([key,"chevron",name,row["name"],a,b])
        diff = ImageChops.difference(*images)
        if diff.getbbox():
            report["issues"].append([key,"pixels",name,diff.getbbox()])
        output["states"][name] = dict(reference=state,icons=icons,
            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
Path(f"target/accordion{suffix}-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:6])
sys.exit(int(bool(report["issues"])))
