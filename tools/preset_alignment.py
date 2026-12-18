"""Check logical alignment, inherited alignment isolation and wrapping."""
import argparse
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageChops

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("--engine", required=True, choices=["quickjs", "v8"])
parser.add_argument("--ruvis-path", type=Path, required=True)
args = parser.parse_args()
root = Path("target/presets/RBody1").resolve()
manifest = root / "Cargo.toml"
if not manifest.exists():
    raise RuntimeError("Run preset_consumer.py for RBody1 first")
folder = root / "alignment"
folder.mkdir(exist_ok=True)
(folder/"src").mkdir(exist_ok=True)
(folder/"src/lib.rs").touch()
(folder/"Cargo.toml").write_bytes(manifest.read_bytes().replace(b"../../../crates/", b"../../../../crates/"))
(folder/"App.ruvue").write_bytes(b"""<script setup>
import { RBody1 } from 'kit'
const content = ref("Alpha")
</script>
<template>
  <window width="240px" height="180px" class="page">
    <div class="narrow"><RBody1>Alpha Alpha</RBody1><RBody1 :wrap="false">Alpha Alpha</RBody1></div>
    <div dir="rtl"><RBody1 block>{{ content }}</RBody1><RBody1 block align="end">{{ content }}</RBody1></div>
    <div class="center"><RBody1 block>{{ content }}</RBody1></div>
    <RBody1 block align="center">{{ content }}</RBody1>
    <RBody1 block align="end">{{ content }}</RBody1>
  </window>
</template>
<style scoped>
.page { color-scheme: light dark; background: light-dark(#ffffff,#292929); color: light-dark(#242424,#ffffff); }
.narrow { width: 62px; }
.center { text-align: center; }
</style>
""")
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
        boxes = [delta.crop((0,i*20*scale,240*scale,(i+1)*20*scale)).getbbox() for i in range(9)]
        print(key,boxes)
        (folder/(key+".json")).write_bytes(json.dumps(dict(boxes=boxes,trace=data)).encode())
        if (not all(boxes[:8]) or boxes[8] or boxes[0]!=boxes[1] or boxes[2][2]<=boxes[1][2]
                or boxes[3]!=boxes[7] or boxes[4]!=boxes[5] or boxes[4][0]>scale
                or boxes[3][2]<(240-1)*scale or abs(boxes[6][0]+boxes[6][2]-240*scale)>2*scale):
            failures.append(key)
if failures:
    raise ValueError(failures)
