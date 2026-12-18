"""Check avatar badge cutouts against stable browser frames."""
from pathlib import Path
import json
import subprocess
import shutil
import sys
from PIL import Image, ImageChops
from evidence import digest

cli, renderer, engine = sys.argv[1:4]
app = Path("examples/avatar")
web = Path("target/avatar-badge-web")
out = Path("target/avatar-badge-"+engine)
out.mkdir(parents=True,exist_ok=True)
for name in ("lib.rs","Badge.ruvue"):
    shutil.copyfile(app/name,out/name)
manifest = out/"Cargo.toml"
manifest.write_bytes((app/"Cargo.toml").read_bytes().replace(b"App.ruvue",b"Badge.ruvue"))
ref = json.loads((web/"reference.json").read_bytes())
assert ref["version"]=="9.75.0" and len(ref["cases"])==4
issues = []
for key,case in ref["cases"].items():
    if key not in sys.argv[4:] and len(sys.argv)>4:
        continue
    theme,ratio = key.split("-")
    scale = int(ratio)
    expected = web/(key+".png")
    assert case["hashes"]==[digest(expected)]*5 and len(case["rows"])==6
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
        badge = row["badge"]
        r = badge["width"] / 2
        cx = (badge["x"]+r)*scale
        cy = (badge["y"]+r)*scale
        gap = 2 if r >= 10 else 1
        if not row["mask"].startswith("radial-gradient("):
            raise ValueError(row)
        # Compare every gap pixel against the actual background in the browser.
        margin = int((r+gap+1)*scale)
        gap_points = [(i,j) for i in range(int(cx)-margin,int(cx)+margin)
                      for j in range(int(cy)-margin,int(cy)+margin)
                      if r*scale <= ((i+.5-cx)**2+(j+.5-cy)**2)**.5 < (r+gap)*scale]
        mismatches = sum(a.getpixel(pt)!=b.getpixel(pt) for pt in gap_points)
        if mismatches:
            issues.append([key,row["label"],"gap",mismatches,len(gap_points)])
        if a.getpixel((int(cx),int(cy)))!=b.getpixel((int(cx),int(cy))):
            issues.append([key,row["label"],"center"])
        if item["bounds"] != box:
            issues.append([key,row["label"],"geometry",box,item["bounds"]])
    delta = ImageChops.difference(a,b)
    if delta.getbbox():
        issues.append([key,"pixels",delta.getbbox()])
(out/("issues"+"".join(sys.argv[4:])+".json")).write_bytes(json.dumps(issues).encode())
print(engine,issues[:7])
sys.exit(int(bool(issues)))
