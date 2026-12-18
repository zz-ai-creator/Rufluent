"""Verify a single public typography export and slot isolation in a separate package."""
import argparse
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageChops

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("name")
parser.add_argument("--ruvis-path", type=Path, required=True)
parser.add_argument("--engine", choices=["quickjs","v8"], required=True)
args = parser.parse_args()
data = json.loads(Path("catalog/themes.json").read_bytes())
names = {"R"+key[0].upper()+key[1:]:key for key in data["typography"]}
names["RText"] = "body1"
token = names[args.name]
out = Path("target/presets").resolve() / args.name
out.mkdir(parents=True,exist_ok=True)
(out / "src").mkdir(exist_ok=True)
(out / "src/lib.rs").touch()
manifest = out / "Cargo.toml"
manifest.write_bytes(b"""[workspace]
[package]
name = "preset-consumer"
version = "0.1.0"
edition = "2024"
[dependencies]
kit = { package = "rufluent", path = "../../../crates/rufluent" }
[package.metadata.ruvue]
entry = "App.ruvue"
""")
source = """<script setup>
import { NAME as Sample } from 'kit'
const content = ref("Alpha")
function change() { content.value = "Beta" }
</script>
<template>
  <window width="480px" height="520px">
    <div class="page">
      <Sample block align="end" :wrap="false">{{ content }}</Sample>
      <Sample block>Alpha reference</Sample>
      <Sample block italic underline>Styled</Sample>
      <div role="button" aria-label="Change" @click="change">Change</div>
      <Sample block>Unchanged</Sample>
      <div role="button" aria-label="After" @click="change">After</div>
    </div>
  </window>
</template>
<style scoped>
.page { color-scheme: light dark; color: light-dark(#242424,#ffffff); background: light-dark(#ffffff,#292929); }
</style>
"""
(out / "App.ruvue").write_bytes(source.replace("NAME",args.name).encode())
for scheme in ("light","dark"):
    theme = data["themes"]["web"+scheme.title()+"Theme"]
    spec = data["typography"][token]
    def value(prop):
        return int(str(theme[spec[prop][6:-1]]).removesuffix("px"))
    for scale in (1,2):
        key = f"{args.engine}-{scheme}-{scale}"
        frame = out / (key+".png")
        def style(label):
            return {"assertStyle":dict(label=label, fontSize=value("fontSize"),
                                       fontWeight=value("fontWeight"), color=theme["colorNeutralForeground1"])}
        steps = [style("Alpha"),style("Unchanged"),{"screenshot":frame.as_posix()},
                 {"key":"Tab"},{"assertFocused":"Change"},{"key":"Enter"},style("Beta"),
                 {"assertVisible":"Unchanged"},{"key":"Tab"},{"assertFocused":"After"}]
        scenario = out / (key+"-steps.json")
        scenario.write_bytes(json.dumps(steps).encode())
        result = subprocess.run([args.cli,"test","--manifest-path",manifest,"--engine",args.engine,
            "--theme",scheme,"--scale",str(scale),"--ruvis-path",args.ruvis_path,
            "--scenario",scenario,"--json"],capture_output=True,timeout=150)
        (out / (key+".json")).write_bytes(result.stdout)
        report = json.loads(result.stdout)
        if (result.returncode or report["engine"] != args.engine or report["diagnostics"] or not report["ok"]
                or len(report["steps"])!=len(steps) or not all(s["ok"] for s in report["steps"])):
            raise ValueError((key,report["diagnostics"][:3]))
        image = Image.open(frame).convert("RGB")
        height = value("lineHeight") * scale
        if image.size != (480*scale,520*scale):
            raise ValueError(image.size)
        def extent(i):
            crop = image.crop((0,i*height,image.width,(i+1)*height))
            return ImageChops.difference(crop,Image.new("RGB",crop.size,theme["colorNeutralBackground1"])).getbbox()
        first,second = extent(0),extent(1)
        if not first or not second or first[0] < image.width/2 or second[0] >= image.width/2:
            raise ValueError((key,"alignment or slot leakage",first,second))
        print(args.name,key,len(steps),first,second)
