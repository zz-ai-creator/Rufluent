"""Check avatar activity against stable browser frames."""
from pathlib import Path
import json
import subprocess
import shutil
import sys
from PIL import Image, ImageChops
from evidence import digest

cli, renderer, engine = sys.argv[1:]
app = Path("examples/avatar")
web = Path("target/avatar-active-web")
out = Path("target/avatar-active-"+engine)
out.mkdir(parents=True,exist_ok=True)
for name in ("lib.rs","Active.ruvue"):
    shutil.copyfile(app/name,out/name)
manifest = out/"Cargo.toml"
manifest.write_bytes((app/"Cargo.toml").read_bytes().replace(b"App.ruvue",b"Active.ruvue"))
ref = json.loads((web/"reference.json").read_bytes())
assert ref["version"]=="9.75.0" and len(ref["cases"])==4
issues = []
for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    expected = web/(key+".png")
    assert case["hashes"]==[digest(expected)]*5 and len(case["rows"])==5
    native = out/(key+".png")
    steps = [{"inspect":r["label"]} for r in case["rows"]]+[{"screenshot":native.as_posix()}]
    scenario = out/(key+"-steps.json")
    scenario.write_bytes(json.dumps(steps).encode())
    cmd = [cli,"test","--manifest-path",str(manifest),"--engine",engine,"--ruvis-path",renderer,
           "--theme",theme,"--scale",ratio,"--scenario",str(scenario),"--json"]
    d = json.loads(subprocess.run(cmd,capture_output=True,timeout=120).stdout)
    (out/(key+".json")).write_bytes(json.dumps(d).encode())
    if (d["diagnostics"] or not d["ok"] or d["engine"]!=engine or
            len(d["steps"])!=len(steps) or not all(step["ok"] for step in d["steps"])):
        raise ValueError(d["diagnostics"])
    a,b = [Image.open(f).convert("RGB") for f in (expected,native)]
    for row,item in zip(case["rows"],d["steps"][:-1],strict=True):
        if item["semantics"]["role"] != "Image" or item["semantics"]["accessibilityHidden"]:
            raise ValueError(item)
        box = row["box"]
        x = round((box["x"]+box["width"]/2)*scale)
        y = round((box["y"]+box["height"]/2)*scale)
        if row["margin"].startswith("-"):
            point=(x,int((box["y"]+float(row["margin"][:-2])+float(row["stroke"][:-2])/2)*scale))
            if a.getpixel(point)!=b.getpixel(point):
                issues.append([key,row["label"],"ring",a.getpixel(point),b.getpixel(point)])
            radius = round((box["width"]/2-float(row["margin"][:-2]))*scale)
            width = round(float(row["stroke"][:-2])*scale)
            for axis,dx,dy in [("left",-1,0),("right",1,0),("top",0,-1),("bottom",0,1)]:
                points = [(x+dx*i+min(dx,0),y+dy*i+min(dy,0))
                          for i in range(radius-width-1,radius+1)]
                profile = [[im.getpixel(pt) for pt in points] for im in (a,b)]
                if profile[0] != profile[1]:
                    issues.append([key,row["label"],axis,*profile])
        if item["bounds"] != box:
            issues.append([key,row["label"],"geometry",box,item["bounds"]])
    delta = ImageChops.difference(a,b)
    if delta.getbbox():
        issues.append([key,"pixels",delta.getbbox()])
(out/"issues.json").write_bytes(json.dumps(issues).encode())
print(engine,issues[:7])
sys.exit(int(bool(issues)))
