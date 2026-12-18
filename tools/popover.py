"""Measure one continuous popover session per scale and theme against React."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
entry = Path("examples/popover/App.ruvue")
root = Path("target/popover")
ref = root/"react.json"
web = json.loads(ref.read_text())
assert web["version"]=="9.75.0" and set(web["cases"])=={"light-1","light-2","dark-1","dark-2"}
files = [ref, *sorted(entry.parent.glob("*.ruvue")), Path("tools/popover.py"), Path("tools/preview.py"),
         Path("crates/rufluent/components/RButton.ruvue"), Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RPopover*.ruvue")),
         *[Path("tools/reference")/n for n in ("popover.jsx","popover.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,version=web["version"],browser=web["browser"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
for key, trace in web["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    assert len(trace)==10 and sum("frames" in r for r in trace)==4
    steps = []
    spans = []
    for i,row in enumerate(trace):
        action = row["action"]
        if action=="outside":
            steps.extend([{"pointerDown":[600,400]},{"pointerUp":[600,400]}])
        elif action in ("Tab","Enter","Escape"):
            steps.append({"key":action})
        else:
            b = trace[i-1]["boxes"][action]
            pt = [round(b["x"]+b["width"]/2),round(b["y"]+b["height"]/2)]
            steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt}])
        start = len(steps)
        if "frames" in row:
            steps.append({"screenshot":(root/f"{key}-{i}-{engine}.png").as_posix()})
        steps.extend({"inspect":name} for name in row["boxes"] if name!="surface")
        if "Review" not in row["boxes"]:
            steps.append({"assertHidden":"Review"})
        spans.append((start,len(steps)))
    scenario = root/f"{key}-{engine}.json"
    scenario.write_text(json.dumps(steps))
    cmd=[cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--theme",theme,"--scale",ratio,
         "--engine",engine,"--scenario",str(scenario),"--json"]
    proc=preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    data=json.loads(proc.stdout)
    if data.get("engine")!=engine:
        raise RuntimeError(data["diagnostics"])
    events=[e["args"] for e in data["events"] if e["name"]=="changed"]
    rows=[]
    case=report["cases"][key]=dict(events=events,rows=rows,steps=len(data["steps"]))
    if events!=trace[-1]["events"]:
        report["issues"].append([key,"events",events])
    if not data["ok"]:
        case["failure"]=data["diagnostics"]
        report["issues"].append([key,data["diagnostics"][0]["message"]])
    for i,(refrow,(start,end)) in enumerate(zip(trace,spans,strict=True)):
        if end>len(data["steps"]) or not all(s["ok"] for s in data["steps"][start:end]):
            break
        row=dict(action=refrow["action"],buttons={},focus=[])
        rows.append(row)
        for item in data["steps"][start:end]:
            if item["action"]!="inspect":
                continue
            label=item["label"]
            sem=item["semantics"]
            box=item["bounds"]
            row["buttons"][label]=dict(bounds=box,expanded=sem["expanded"],role=sem["role"])
            if sem["focused"]:
                row["focus"].append(label)
            b=refrow["boxes"][label]
            if sem["role"]!="Button" or (b["expanded"] is not None and sem["expanded"]!=(b["expanded"]=="true")):
                report["issues"].append([key,i,label,"semantics"])
            if max(abs(box[k]-b[k]) for k in ("x","y","width","height"))>1:
                report["issues"].append([key,i,label,"geometry",box])
        if row["focus"]!=[refrow["focus"]]:
            report["issues"].append([key,i,"focus",refrow["focus"],row["focus"]])
        if "frames" in refrow:
            src=root/f"{key}-{i}.png"
            dst=root/f"{key}-{i}-{engine}.png"
            assert refrow["frames"]==[digest(src)]*5
            images=[Image.open(p).convert("RGB") for p in (src,dst)]
            assert all(im.size==(640*scale,480*scale) for im in images)
            row["native"]=digest(dst)
            diff=ImageChops.difference(*images)
            row["changedPixels"]=sum(n for n,c in diff.getcolors(640*480*scale*scale) if c!=(0,0,0))
            surface = refrow["boxes"]["surface"]
            x, y, w, h = (surface[k] for k in ("x","y","width","height"))
            rect = tuple(round(v * scale) for v in (x,y,x+w,y+h))
            inside = diff.crop(rect)
            row["surfacePixels"] = sum(n for n,c in inside.getcolors(inside.width*inside.height) if c!=(0,0,0))
            row["outsidePixels"] = row["changedPixels"] - row["surfacePixels"]
            if row["changedPixels"]:
                report["issues"].append([key,i,"pixels",row["changedPixels"]])
            def ink(image,box):
                x,y,w,h=[round(box[k]*scale) for k in ("x","y","width","height")]
                pad=5*scale
                crop=image.crop((x+pad,y+pad,x+w-pad,y+h-pad))
                background=Image.new("RGB",crop.size,crop.getpixel((0,0)))
                return ImageChops.difference(crop,background).convert("L").point(lambda v:255 if v>32 else 0).getbbox()
            a=ink(images[0],refrow["boxes"]["Review"])
            b=ink(images[1],row["buttons"]["Review"]["bounds"])
            row["labelInk"]=[a,b]
            if not a or not b or max(abs(x-y) for x,y in zip(a,b,strict=True))>scale:
                report["issues"].append([key,i,"labelInk",a,b])
            b=refrow["boxes"]["surface"]
            pair=row["fill"]=[im.getpixel((round((b["x"]+6)*scale),round((b["y"]+10)*scale))) for im in images]
            if pair[0]!=pair[1]:
                report["issues"].append([key,i,"surface",pair])
(root/f"{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
