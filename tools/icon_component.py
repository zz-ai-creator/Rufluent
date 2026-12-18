"""Compare public RIcon consumers with Fluent System Icons."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageChops
from evidence import digest

cli, renderer, engine = sys.argv[1:]
root = Path("target/icons")
web = root/"web"
ref = json.loads((web/"reference.json").read_bytes())
if (ref["version"],ref["icons"]) != ("9.75.0","2.0.344"):
    raise ValueError("Wrong reference version")
out = Path("target") / ("icon-"+engine)
source = Path("examples/icon")
files = [source/name for name in ("App.ruvue","Chevron.ruvue","Toggle.ruvue","Cargo.toml","src/lib.rs")]
for path in files:
    dest = out/path.relative_to(source)
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,dest)
files.extend([Path("crates/rufluent/components/foundations/RIcon.ruvue"),
              Path("tools/reference/icon-component.jsx"), Path("tools/reference/icon-component.cjs"),
              Path("tools/icon_component.py"), Path("crates/rufluent/src/index.ts")])
report = dict(cli=digest(Path(cli)), engine=engine, cases={}, issues=[],
              sources={p.as_posix():digest(p) for p in files})
for theme in ("light","dark"):
    for scale in (1,2):
        key = f"{theme}-{scale}"
        case = ref["cases"][key]
        expected = web/(key+".png")
        if case["hashes"] != [digest(expected)]*5 or len(case["rows"]) != 4:
            raise ValueError(key)
        def run(action,*args):
            cmd = [cli, action, "--manifest-path", str(out/"Cargo.toml"), "--engine", engine,
                   "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale), "--json", *args]
            result = subprocess.run(cmd, capture_output=True, timeout=120)
            data = json.loads(result.stdout)
            if result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != engine:
                raise ValueError(data["diagnostics"])
            return data
        nodes = run("tree")["elements"]
        (out/(key+".json")).write_bytes(json.dumps(nodes).encode())
        for row in case["rows"]:
            if row["path"] not in (out/"Chevron.ruvue").read_text():
                raise ValueError("Different icon path")
            rect = {k:row[k] for k in ("x","y","width","height")}
            box, glyph = [n for n in nodes if n["layoutBounds"] == rect]
            hidden = row["hidden"] == "true"
            if (box["accessibilityHidden"] != hidden or glyph["accessibilityHidden"] != hidden or
                    box["focused"] or (not hidden and (box["role"] != "Image" or box["label"] != row["name"]))):
                raise ValueError((key,box))
        native = out/(key+".png")
        run("render","--output",str(native))
        a,b = [Image.open(p).convert("RGB") for p in (expected,native)]
        if a.size != b.size or a.size != (240*scale,96*scale):
            raise ValueError((a.size,b.size))
        # An antialiased edge can change coverage but must not lose its hue.
        colors = []
        for row in case["rows"]:
            bounds = (row["x"]*scale,row["y"]*scale,(row["x"]+row["width"])*scale,(row["y"]+row["height"])*scale)
            def channels(image):
                return [lo if theme=="light" else hi for lo,hi in image.crop(bounds).getextrema()]
            reference,actual = channels(a),channels(b)
            colors.append(dict(reference=reference,native=actual))
            if len(set(reference))>1 and len(set(actual))==1:
                report["issues"].append([key,row["name"],"lost color",reference,actual])
        delta = ImageChops.difference(a,b)
        r,g,b = delta.split()
        count = delta.width*delta.height - ImageChops.lighter(ImageChops.lighter(r,g),b).histogram()[0]
        if count:
            report["issues"].append([key,count])
            delta.save(out/(key+"-diff.png"))
        report["cases"][key] = dict(native=digest(native), reference=digest(expected), differentPixels=count,
                                    channels=colors,bounds=delta.getbbox(), peak=delta.getextrema())
toggle = Path("target") / ("toggle-icon-"+engine)
(toggle/"src").mkdir(parents=True,exist_ok=True)
for path in source/"Chevron.ruvue", source/"Toggle.ruvue", source/"src/lib.rs":
    shutil.copyfile(path, toggle/path.relative_to(source))
(toggle/"Cargo.toml").write_bytes((source/"Cargo.toml").read_bytes().replace(b"App.ruvue",b"Toggle.ruvue"))
steps = [{"inspect":"Expand"},{"key":"Tab"},{"assertFocused":"Toggle"},{"key":"Enter"},
         {"assertHidden":"Expand"},{"key":"Tab"},{"assertFocused":"After"},{"key":"Shift+Tab"},{"assertFocused":"Toggle"},
         {"key":"Enter"},{"inspect":"Expand"},{"key":"Tab"},{"assertFocused":"After"}]
scenario = toggle/"test.json"
scenario.write_bytes(json.dumps(steps).encode())
for key in report["cases"]:
    theme,ratio = key.split("-")
    cmd = [cli,"test","--manifest-path",str(toggle/"Cargo.toml"),"--engine",engine,"--ruvis-path",renderer,
           "--theme",theme,"--scale",ratio,"--scenario",str(scenario),"--json"]
    trace = json.loads(subprocess.run(cmd,capture_output=True,timeout=120).stdout)
    (toggle/(key+".json")).write_bytes(json.dumps(trace).encode())
    if (not trace["ok"] or trace["diagnostics"] or trace["engine"] != engine or
            len(trace["steps"])!=len(steps) or not all(s["ok"] for s in trace["steps"])):
        raise ValueError(trace["diagnostics"])
    for i in (0,10):
        node = trace["steps"][i]["semantics"]
        if node["role"]!="Image" or node["accessibilityHidden"]:
            raise ValueError(node)
    report["cases"][key]["keyboardSteps"] = len(steps)
(out/"results.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
