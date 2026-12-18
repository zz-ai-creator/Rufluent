"""Measure standalone labels against the frozen browser matrix."""
import json
from pathlib import Path
import sys
import subprocess
import re

from PIL import Image, ImageChops
from label_consumer import project
from evidence import digest

cli, renderer = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
root = Path(".local/m10/labels")
entry = Path("examples/label/App.ruvue")
files = [entry,entry.with_name("Labels.ruvue"),Path("crates/rufluent/components/forms/RLabel.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"), Path("tools/labels.py"),Path("tools/label_consumer.py"),entry.with_name("Cargo.toml"),Path("crates/rufluent/src/index.ts"),
         *[Path("tools/reference")/name for name in ("labels.cjs","labels.jsx","stable.cjs","package-lock.json")]]
ref = json.loads((root/"reference.json").read_text())
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Incorrect browser matrix")
out, manifest = project(entry, engine)
report = dict(engine=engine,cliSha256=digest(Path(cli)),browser=ref["browser"],version=ref["version"],
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])


def ink(image, rect):
    crop = image.crop(rect)
    delta = ImageChops.difference(crop,Image.new("RGB",crop.size,image.getpixel((0,0))))
    bounds = delta.convert("L").point(lambda v:255 if v>32 else 0).getbbox()
    if not bounds:
        raise ValueError("Empty label")
    return bounds


for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    web = root/(key+".png")
    if case["hashes"]!=[digest(web)]*5 or len(case["rows"])!=7:
        raise ValueError("Incomplete or unstable label capture")
    def run(action,*args):
        cmd = [cli,action,"--manifest-path",str(manifest),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = subprocess.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data
    nodes = run("tree")["elements"]
    path = out/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    if any(im.size!=(240*scale,240*scale) for im in images):
        raise ValueError("Unexpected viewport")
    delta = ImageChops.difference(*images)
    red, green, blue = delta.split()
    pixels = delta.width*delta.height - ImageChops.lighter(ImageChops.lighter(red,green),blue).histogram()[0]
    if pixels:
        report["issues"].append([key,"pixels",pixels,delta.getbbox()])
    rows = []
    steps = []
    for row in case["rows"]:
        marker = row["marker"]
        title = row["text"] if not marker else row["text"].removesuffix(marker["text"])
        for label,style in [(title,row)]+([(marker["text"],marker)] if marker else []):
            color = bytes(map(int,re.findall(r"\d+",style["color"]))).hex()
            steps.append({"assertStyle":dict(label=label,color="#"+color,
                fontSize=int(style["fontSize"][:-2]),fontWeight=int(style["fontWeight"]))})
        index, = [i for i,n in enumerate(nodes) if n["text"]==title]
        parent = nodes[index-1]
        if (parent["role"] != "Label" or parent["label"] != title or parent["labelFor"] is not None
                or parent["accessibilityHidden"] or parent["focused"] or nodes[index]["accessibilityHidden"]):
            raise ValueError(("Wrong standalone semantics", title, parent))
        actual = parent["bounds"]
        def edges(box):
            return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]
        error = max(abs(a-b) for a,b in zip(edges(actual),edges(row)))
        if marker:
            if (nodes[index+2]["text"]!=marker["text"] or not nodes[index+1]["accessibilityHidden"]
                    or not nodes[index+2]["accessibilityHidden"]):
                raise ValueError("Wrong required slot")
            error = max(error,abs(nodes[index+2]["bounds"]["x"]-marker["x"]-float(marker["paddingLeft"][:-2])))
        rect = (0,row["y"]*scale,240*scale,(row["y"]+row["height"])*scale)
        a,b = [ink(im,rect) for im in images]
        ink_error = max(abs(x-y) for x,y in zip(a,b))/scale
        if max(error,ink_error)>1:
            report["issues"].append([key,title,error,ink_error])
        rows.append(dict(reference=row,native=actual,edgeError=error,ink=[a,b],inkError=ink_error))
    scenario = out/(key+".json")
    scenario.write_text(json.dumps(steps))
    checked = run("test","--scenario",str(scenario))
    if len(checked["steps"])!=len(steps) or not all(s["ok"] for s in checked["steps"]):
        raise ValueError("Incomplete styles")
    report["cases"][key]=dict(differentPixels=pixels,peak=delta.getextrema(),styles=steps,frames=case["hashes"],nativeSha256=digest(path),rows=rows)
(out/"results.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine, "28 label comparisons", report["issues"])
sys.exit(int(bool(report["issues"])))
