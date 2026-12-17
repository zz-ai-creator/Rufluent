"""Check determinate progress against stable React frames after each activation."""
import json
from pathlib import Path
import re
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/progress/App.ruvue")
root = Path(".local/m10/progress")
ref = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Progress.ruvue"),Path("tools/progress.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/p for p in ("RButton.ruvue","RTheme.ruvue","feedback/RProgressBar.ruvue")],
         *[Path("tools/reference")/p for p in ("progress.cjs","progress.jsx","stable.cjs","package-lock.json")]]
report = dict(version=ref["version"],engine=engine,browser=ref["browser"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Invalid progress matrix")


def color(box):
    return tuple(map(int,re.findall(r"\d+",box["backgroundColor"])))


for key,states in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    steps = []
    output = []
    for i,state in enumerate(states):
        if state["hashes"]!=[digest(root/f"{key}-{i}.png")]*5 or len(state["rows"])!=6:
            raise ValueError("Incomplete progress reference")
        if i:
            steps.append({"click":"Advance"})
        for item in state["rows"]:
            steps.append({"assertSemantics":dict(label=item["name"],role="ProgressBar",
                valueMin=item["min"],valueMax=item["max"],valueNow=float(item["value"]))})
        steps.append({"screenshot":(root/f"{key}-{i}-{engine}.png").as_posix()})
    scenario = root/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
           "--theme",theme,"--scale",ratio,"--scenario",str(scenario),"--json"]
    proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(proc.stdout)
    if proc.returncode or not data["ok"] or data["engine"]!=engine or len(data["steps"])!=39:
        raise RuntimeError(data["diagnostics"])
    if [(e["name"],e["args"]) for e in data["events"]]!=[("pressed",["Advance"])]*4:
        raise ValueError("Incorrect activation sequence")
    for i,state in enumerate(states):
        images = [Image.open(root/f"{key}-{i}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        if any(im.size!=(240*scale,200*scale) for im in images):
            raise ValueError("Incorrect viewport")
        rows = []
        for item in state["rows"]:
            rail,bar = item["rail"],item["bar"]
            x,y,w,h = [int(rail[n]*scale) for n in ("x","y","width","height")]
            rect = (0,y-3*scale,240*scale,y+h+3*scale)
            bounds = []
            widths = []
            samples = []
            fill,canvas = color(bar),color(rail)
            def distance(pixel,target):
                return sum((v-c)**2 for v,c in zip(pixel,target))
            for im in images:
                crop = im.crop(rect)
                bg = Image.new("RGB",crop.size,im.getpixel((0,0)))
                bounds.append(ImageChops.difference(crop,bg).getbbox())
                line = [im.getpixel((j,y+h//2)) for j in range(x,x+w)]
                widths.append(sum(distance(pixel,fill)<distance(pixel,canvas) for pixel in line))
                samples.append([line[5*scale],line[-5*scale]])
            delta = max(abs(a-b) for a,b in zip(*bounds))/scale
            expected = [fill if col<bar["width"] else canvas for col in (5,rail["width"]-5)]
            if (delta>1 or abs(widths[0]-widths[1])>scale or samples[0]!=samples[1]
                    or samples[0]!=expected or abs(widths[0]/scale-bar["width"])>1):
                report["issues"].append([key,i,y,delta,widths,samples])
            rows.append(dict(reference=item,bounds=bounds,edgeError=delta,fillWidths=widths,samples=samples))
        output.append(dict(semantics=steps[i*8:i*8+6],frames=state["hashes"],native=digest(root/f"{key}-{i}-{engine}.png"),rows=rows))
    report["cases"][key]=output
Path(f"catalog/progress-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:3])
sys.exit(int(bool(report["issues"])))
