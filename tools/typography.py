"""Verify every preset's resolved style, bounds and rendered ink against React."""
import json
import os
from pathlib import Path
import re
import sys
import shutil
import subprocess

from PIL import Image, ImageChops
from evidence import digest

cli,renderer,engine = sys.argv[1:4]
suite = sys.argv[4] if len(sys.argv)>4 else "typography"
assert suite in ("text","typography")
samples = suite=="text"
root = Path(".local/m10")/suite
ref = json.loads((root/"reference.json").read_text())
entry = Path("examples")/suite/"App.ruvue"
files = [entry,entry.with_name("Samples.ruvue" if samples else "Presets.ruvue"),Path("tools/typography.py"),Path("tools/preview.py"),
         Path("catalog/themes.json"),Path("tools/presets.py"),Path("crates/rufluent/components/RTheme.ruvue"),
         *([Path("crates/rufluent/components/foundations/RText.ruvue")] if samples else sorted(Path("crates/rufluent/components/typography").glob("*.ruvue"))),
         *[Path("tools/reference")/n for n in ("typography.cjs","typography.jsx","stable.cjs","package-lock.json")]]
out = Path("target") / suite
out.mkdir(parents=True, exist_ok=True)
if samples:
    files.append(Path("crates/rufluent/components/typography/RPresetLine.ruvue"))
files.extend([entry.with_name("Cargo.toml"), Path("crates/rufluent/themes/typography.css"),
              Path("crates/rufluent/src/index.ts"), Path("crates/rufluent/Cargo.toml")])
for name in ["App.ruvue","Samples.ruvue" if samples else "Presets.ruvue","Cargo.toml","src/lib.rs"]:
    (out/name).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(entry.parent/name,out/name)
report = dict(engine=engine,cliSha256=digest(Path(cli)),browser=ref["browser"],version=ref["version"],
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected typography reference")
binary = None
for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    web = root/(key+".png")
    if case["hashes"]!=[digest(web)]*5 or len(case["rows"])!=(14 if samples else 17):
        raise ValueError("Unstable or incomplete Web capture")
    def run(action,*args):
        global binary
        if binary is None:
            cmd = [cli, action, "--manifest-path", str(out/"Cargo.toml"), "--backend", "ruvis",
                   "--ruvis-path", renderer, "--theme", theme, "--scale", ratio,
                   "--engine", engine, "--json", *args]
            env = dict(os.environ, RUVUE_DEV_HOST="off", RUVUE_OUTPUT_DIR=str((out/"compiled").resolve())) if samples else None
            result = subprocess.run(cmd, capture_output=True, env=env, timeout=240)
            data = json.loads(result.stdout)
            if result.returncode or not data["ok"] or data["engine"] != engine or data["diagnostics"]:
                raise RuntimeError(data["diagnostics"])
            if samples:
                binary = Path(data["executable"]).resolve(strict=True)
                if not binary.is_relative_to(Path("target").resolve()):
                    raise ValueError(binary)
                report["binarySha256"] = digest(binary)
        else:
            if digest(binary) != report["binarySha256"]:
                raise RuntimeError("Consumer changed during replay")
            opts = dict(command=action, theme=theme, scale=scale)
            if action == "test":
                opts["scenario"] = str(Path(args[1]).resolve())
            result = subprocess.run([binary,json.dumps(opts)], capture_output=True, timeout=30, check=True)
            data = json.loads(result.stdout)
            if data.get("diagnostics") or not data.get("ok",True):
                raise RuntimeError(data.get("diagnostics"))
        return data
    native = out/(key+"-"+engine+".png")
    steps = [{"screenshot":native.as_posix()}]
    for row in case["rows"]:
        color = bytes(map(int,re.findall(r"\d+",row["color"]))).hex()
        steps.append({"assertStyle":dict(label=row["text"],color="#"+color,
            fontSize=int(row["fontSize"][:-2]),fontWeight=int(row["fontWeight"]))})
    scenario = out/(engine+"-"+key+".json")
    scenario.write_text(json.dumps(steps))
    trace = run("test","--scenario",str(scenario))
    if len(trace["steps"])!=len(steps) or not all(s["ok"] for s in trace["steps"]):
        raise ValueError("Missing style checks")
    nodes = run("tree")["elements"]
    images = [Image.open(path).convert("RGB") for path in (web,native)]
    if any(im.size!=(400*scale,640*scale) for im in images):
        raise ValueError("Incorrect viewport")
    rows = []
    for row in case["rows"]:
        node, = [n for n in nodes if n["text"]==row["text"]]
        box = node["bounds"]
        if (node["label"] != row["text"] or node["focused"] or node["disabled"]):
            report["issues"].append([key,row["text"],"text semantics"])
        def edges(b):
            return b["x"],b["y"],b["x"]+b["width"],b["y"]+b["height"]
        delta = max(abs(a-b) for a,b in zip(edges(box),edges(row)))
        region = (0,(row["y"]-2)*scale,400*scale,(row["y"]+row["height"]+2)*scale)
        def ink(im):
            crop = im.crop(region)
            bg = Image.new("RGB",crop.size,im.getpixel((0,0)))
            return ImageChops.difference(crop,bg).convert("L").point(lambda x:255 if x>32 else 0).getbbox()
        a,b = map(ink,images)
        error = max(abs(x-y) for x,y in zip(a,b))/scale
        r, g, b_channel = ImageChops.difference(*[im.crop(region) for im in images]).split()
        changed = r.width*r.height - ImageChops.lighter(ImageChops.lighter(r,g),b_channel).histogram()[0]
        rows.append(dict(differentPixels=changed,reference=row,native=box,ink=[a,b],edgeError=delta,inkError=error))
        if delta>1 or error>1 or (samples and changed):
            report["issues"].append([key,row["text"],delta,error])
    delta_image = ImageChops.difference(*images)
    red, green, blue = delta_image.split()
    different = images[0].width * images[0].height - ImageChops.lighter(
        ImageChops.lighter(red, green), blue).histogram()[0]
    report["cases"][key] = dict(differentPixels=different,frames=case["hashes"],native=digest(native),styles=steps[1:],rows=rows)
(out/f"{suite}-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
