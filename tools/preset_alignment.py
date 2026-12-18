"""Check logical alignment, inherited alignment isolation and wrapping."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageChops

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
catalog = json.loads(Path("catalog/themes.json").read_bytes())
names = {"R"+k[0].upper()+k[1:]:k for k in catalog["typography"]}
names["RText"] = "body1"
parser.add_argument("name", nargs="?", default="RBody1", choices=names)
parser.add_argument("--engine", required=True, choices=["quickjs", "v8"])
parser.add_argument("--ruvis-path", type=Path, required=True)
args = parser.parse_args()
spec = catalog["typography"][names[args.name]]
tokens = catalog["themes"]["webLightTheme"]
font = int(tokens[spec["fontSize"][6:-1]].removesuffix("px"))
line = int(tokens[spec["lineHeight"][6:-1]].removesuffix("px"))
width = max(240, 10*font)
narrow = 62 if args.name in ("RBody1","RText") else 4*font
root = Path("target/presets").resolve() / args.name
manifest = root / "Cargo.toml"
if not manifest.exists():
    raise RuntimeError("Run preset_consumer.py for this preset first")
folder = root / "alignment"
folder.mkdir(exist_ok=True)
(folder/"src").mkdir(exist_ok=True)
(folder/"src/lib.rs").touch()
(folder/"Cargo.toml").write_bytes(manifest.read_bytes().replace(b"../../../crates/", b"../../../../crates/"))
source = """<script setup>
import { RBody1 } from 'kit'
const content = ref("Alpha")
</script>
<template>
  <window width="240px" height="180px" class="page">
    <div class="narrow"><RBody1>Alpha Alpha</RBody1><RBody1 :wrap="false">Alpha Alpha</RBody1></div>
    <div class="group" dir="rtl"><RBody1 block>{{ content }}</RBody1><RBody1 block align="end">{{ content }}</RBody1></div>
    <div class="center"><RBody1 block>{{ content }}</RBody1></div>
    <RBody1 block align="center">{{ content }}</RBody1>
    <RBody1 block align="end">{{ content }}</RBody1>
  </window>
</template>
<style scoped>
.page { color-scheme: light dark; background: light-dark(#ffffff,#292929); color: light-dark(#242424,#ffffff); }
.group { overflow: visible; }
.narrow { overflow: visible; width: 62px; }
.center { overflow: visible; text-align: center; }
</style>
"""
source = source.replace("RBody1",args.name).replace("240px",f"{width}px").replace("180px",f"{9*line}px")
(folder/"App.ruvue").write_bytes(source.replace("62px",f"{narrow}px").encode())
reference = json.loads((root/"web/reference.json").read_bytes())
if reference["version"] != "9.75.0":
    raise ValueError("Wrong reference")
failures = []
for theme in ("light","dark"):
    for scale in (1,2):
        key = f"{args.engine}-{theme}-{scale}"
        png = folder / (key + ".png")
        steps = folder / (key + "-steps.json")
        steps.write_bytes(json.dumps([{"screenshot":png.as_posix()}]).encode())
        result = subprocess.run([args.cli,"test","--manifest-path",folder/"Cargo.toml","--engine",args.engine,
            "--ruvis-path",args.ruvis_path,"--theme",theme,"--scale",str(scale),"--scenario",steps,"--json"],
            capture_output=True, timeout=180)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=args.engine or data["diagnostics"]:
            raise ValueError((key,data["diagnostics"]))
        im = Image.open(png).convert("RGB")
        bg = Image.new("RGB", im.size, "#ffffff" if theme=="light" else "#292929")
        delta = ImageChops.difference(im,bg)
        if im.size != (width*scale,9*line*scale):
            raise ValueError(im.size)
        boxes = [delta.crop((0,i*line*scale,width*scale,(i+1)*line*scale)).getbbox() for i in range(9)]
        web_key = f"{theme}-{scale}"
        ref = reference["cases"][web_key]
        web = root/"web"/(web_key+".png")
        if ref["hashes"] != [sha256(web.read_bytes()).hexdigest()]*5:
            raise ValueError("Unstable reference")
        chrome = Image.open(web).convert("RGB")
        if chrome.size != im.size:
            raise ValueError("Mismatched viewport")
        ink = ImageChops.difference(chrome,bg)
        bands = [(0,i*line*scale,width*scale,(i+1)*line*scale) for i in range(9)]
        expected = [ink.crop(b).getbbox() for b in bands]
        # A descender can cross a line boundary. Test the middle of each line
        # separately, retaining the full row and pixel comparisons.
        core = [(0,y+line*scale//4,w,b-line*scale//4) for _,y,w,b in bands]
        centers = [delta.crop(b).getbbox() for b in core]
        expected_centers = [ink.crop(b).getbbox() for b in core]
        def error(a,b):
            if a is None or b is None:
                return 0 if a == b else width
            return max(abs(x-y) for x,y in zip(a,b,strict=True))/scale
        errors = [error(a,b) for a,b in zip(boxes+centers,expected+expected_centers,strict=True)]
        r,g,b = ImageChops.difference(im,chrome).split()
        pixels = im.width*im.height-ImageChops.lighter(ImageChops.lighter(r,g),b).histogram()[0]
        print(key,max(errors),pixels)
        if (not all(centers[:8]) or centers[8] or centers[3]!=centers[7] or centers[4]!=centers[5]
                or max(errors)>1 or centers[2][2]>narrow*scale or centers[2][2]<=centers[1][2]):
            failures.append(key)
        record = dict(boxes=boxes,referenceBoxes=expected,centerBoxes=centers,referenceCenters=expected_centers,
                      errors=errors,differentPixels=pixels,hashes=ref["hashes"],trace=data,passed=key not in failures)
        (folder/(key+".json")).write_bytes(json.dumps(record).encode())
if failures:
    raise ValueError(failures)
