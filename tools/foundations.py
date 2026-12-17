"""Measure standalone foundations against the frozen browser matrix."""
import os
import json
from pathlib import Path
import sys
import re

from PIL import Image, ImageChops
import preview
from evidence import digest

os.environ.setdefault("RUVUE_CACHE_DIR", str(Path("target/ruvue").resolve()))
cli, renderer = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
root = Path(".local/m10/foundations")
entry = Path("examples/foundations/App.ruvue")
files = [entry.with_name("Cargo.toml"),Path("crates/rufluent/icons/RPerson.ruvue"),entry,entry.with_name("Content.ruvue"),*sorted(Path("crates/rufluent/components/foundations").glob("*.ruvue")),entry.with_name("index.ts"),
         Path("crates/rufluent/components/RTheme.ruvue"), Path("tools/foundations.py"),Path("tools/preview.py"),
         *[Path("tools/reference")/name for name in ("foundations.cjs","foundations.jsx","stable.cjs","package-lock.json")]]
ref = json.loads((root/"reference.json").read_text())
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Incorrect browser matrix")
report = dict(engine=engine,cliSha256=digest(Path(cli)),browser=ref["browser"],version=ref["version"],
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])


def ink(image, rect):
    crop = image.crop(rect)
    delta = ImageChops.difference(crop,Image.new("RGB",crop.size,image.getpixel((0,0))))
    bounds = delta.convert("L").point(lambda v:255 if v>0 else 0).getbbox()
    if not bounds:
        raise ValueError("Empty region")
    return bounds


for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    web = root/(key+".png")
    if case["hashes"]!=[digest(web)]*5 or len(case["rows"])!=7:
        raise ValueError("Incomplete or unstable foundation capture")
    def run(action,*args):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data
    tree = run("tree")
    nodes = tree["elements"]
    path = root/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    if any(im.size!=(240*scale,360*scale) for im in images):
        raise ValueError("Unexpected viewport")
    rows = []
    steps = []
    if "structure" in tree:
        mounted = {node["template"]:i for i,node in enumerate(nodes)}
        children = [mounted[node["id"]] for node in tree["structure"] if node["parent"]==2]
        layout = [n["type"] for n in nodes]
    elif layout != [n["type"] for n in nodes]:
        raise ValueError("Different node structure during replay")
    for name,index,row in zip(("body","heading","icon","divider","badge","circle","square"),children,case["rows"],strict=True):
        actual = nodes[index]["bounds"]
        if row["text"]:
            end = next((i for i in children if i > index),len(nodes))
            if [node["text"] for node in nodes[index:end] if node["text"]]!=[row["text"]]:
                raise ValueError("Incorrect text")
            color = bytes(map(int,re.findall(r"\d+",row.get("initialsColor",row["color"])))).hex()
            steps.append({"assertStyle":dict(label=row["text"],color="#"+color,
                fontSize=int(row["fontSize"][:-2]),fontWeight=int(row["fontWeight"]))})
        def edges(box):
            return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]
        error = max(abs(a-b) for a,b in zip(edges(actual),edges(row)))
        rect = (0,row["y"]*scale,240*scale,(row["y"]+row["height"])*scale)
        a,b = [ink(im,rect) for im in images]
        ink_error = max(abs(x-y) for x,y in zip(a,b))/scale
        if max(error,ink_error)>1:
            report["issues"].append([key,name,error,ink_error])
        samples = []
        if name in ("badge","circle","square","divider"):
            for image,bounds in zip(images,(a,b)):
                samples.append(image.getpixel((bounds[0]+5*scale,rect[1]+(bounds[1]+bounds[3])//2)))
            if samples[0]!=samples[1]:
                report["issues"].append([key,name,samples])
        changed = ImageChops.difference(*[im.crop(rect) for im in images])
        rows.append(dict(name=name,reference=row,native=actual,edgeError=error,ink=[a,b],inkError=ink_error,
                         samples=samples,changedPixels=changed.width*changed.height-dict((c,n) for n,c in changed.getcolors(changed.width*changed.height)).get((0,0,0),0)))
    scenario = root/(key+".json")
    scenario.write_text(json.dumps(steps))
    checked = run("test","--scenario",str(scenario))
    if len(checked["steps"])!=len(steps) or not all(s["ok"] for s in checked["steps"]):
        raise ValueError("Incomplete styles")
    report["cases"][key]=dict(styles=steps,frames=case["hashes"],nativeSha256=digest(path),rows=rows)
Path(f"catalog/foundations-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine, "28 foundation comparisons", report["issues"])
sys.exit(int(bool(report["issues"])))
