"""Compare package-specific image slots with five-frame stable Chrome captures."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageChops
from evidence import digest

cli, renderer, engine = sys.argv[1:]
os.environ["CARGO_NET_OFFLINE"] = "true"
os.environ.setdefault("RUVUE_CACHE_DIR", str(Path("target/ruvue").resolve()))
root = Path("target/image-reference")
root.mkdir(parents=True, exist_ok=True)
app = Path("target") / ("image-"+engine)
shutil.copytree("examples/images",app,dirs_exist_ok=True,ignore=shutil.ignore_patterns("target","Cargo.lock"))
web = json.loads((root/"reference.json").read_bytes())
assert web["version"] == "9.75.0" and len(web["cases"]) == 16
report = dict(sizing={},engine=engine, cliSha256=digest(Path(cli)), cases={}, issues=[])
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        scenario = root / f"{key}-{engine}.json"
        steps = json.loads((app/"roles.json").read_bytes())
        roles = len(steps)
        assert roles == 7
        actions = ("initial", "Change", "Fail", "Reset")
        for action in actions:
            if action != "initial":
                steps.append({"click": action})
            steps.append({"assertVisible": "Failed" if action == "Fail" else "Loaded"})
            if action == "Fail":
                steps.append({"assertVisible": "AL"})
            steps.append({"inspect":"Ada Lovelace"})
            path = root / f"{key}-{action}-{engine}.png"
            path.unlink(missing_ok=True)
            steps.append({"screenshot": path.as_posix()})
        scenario.write_bytes(json.dumps(steps).encode())
        result = subprocess.run([cli, "test", "--manifest-path", str(app/"Cargo.toml"),
            "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
            "--engine", engine, "--scenario", str(scenario), "--json"],
            capture_output=True, timeout=180)
        scenario.with_suffix(".log").write_bytes(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr)[-1200:])
        data = json.loads(result.stdout)
        assert data["ok"] and data["engine"] == engine and len(data["steps"]) == len(steps)
        for action,step in zip(steps,data["steps"],strict=True):
            if "inspect" in action:
                node = step["semantics"]
                if node["role"] != "Image" or node["accessibilityHidden"] or node["focused"]:
                    report["issues"].append([key,"avatar identity",node])
        events = [e["name"] for e in data["events"] if e["name"] in ("load","error")]
        if events != ["load"]*9 + ["error"]*2 + ["load"]*2:
            report["issues"].append([key, "image events", events])
        for action in actions:
            name = f"{key}-{action}"
            case = web["cases"][name]
            expected = root / f"{name}.png"
            assert case["hashes"] == [digest(expected)]*5
            actual = root / f"{name}-{engine}.png"
            ref, native = (Image.open(p).convert("RGB") for p in (expected, actual))
            assert native.size == ref.size == (448*scale,160*scale)
            counts = []
            peaks = []
            samples = []
            for index in (0,1,6):
                if action == "Fail" and index:
                    continue
                for x in (12,36):
                    point = ((16+60*index+x)*scale,40*scale)
                    pair = [im.getpixel(point) for im in (ref,native)]
                    samples.append(pair)
                    if pair[0] != pair[1]:
                        report["issues"].append([name,"interior",point,pair])
            for box in case["boxes"]:
                x,y,w,h = (int(box[k]*scale) for k in ("x","y","width","height"))
                region = (x,y,x+w,y+h)
                diff = ImageChops.difference(ref.crop(region), native.crop(region))
                peaks.append([high for low,high in diff.getextrema()])
                counts.append(sum(rgb != (0,0,0) for rgb in zip(*[band.tobytes() for band in diff.split()])))
            report["cases"][name] = dict(differentPixels=counts, peakRGB=peaks, native=digest(actual),
                                        interior=samples, events=events, imageRoles=roles)
            if any(counts):
                report["issues"].append([name, "pixels", counts])
manifest = app/"Cargo.toml"
manifest.write_bytes(manifest.read_bytes().replace(b"src/App.ruvue",b"src/Sizing.ruvue"))
for key in ("light-1","light-2","dark-1","dark-2"):
    theme,scale = key.split("-")
    reference = web["sizing"][key]
    source = root/f"{key}-sizing.png"
    assert reference["hashes"] == [digest(source)]*5
    frame = app/f"{key}-sizing.png"
    scenario = app/f"{key}-sizing.json"
    checks = [{"inspect":box["alt"]} for box in reference["boxes"]]
    scenario.write_bytes(json.dumps(checks+[{"screenshot":frame.as_posix()}]).encode())
    cmd = [cli,"test","--manifest-path",str(manifest),"--ruvis-path",renderer,
           "--engine",engine,"--theme",theme,"--scale",scale,"--scenario",str(scenario),"--json"]
    result = json.loads(subprocess.run(cmd,capture_output=True,timeout=120).stdout)
    if not result["ok"] or result["engine"]!=engine or result["diagnostics"]:
        raise ValueError(result["diagnostics"])
    actual = []
    for step,box in zip(result["steps"][:-1],reference["boxes"],strict=True):
        rect = {k:box[k] for k in ("x","y","width","height")}
        actual.append(step["bounds"])
        if step["bounds"]!=rect or step["semantics"]["role"]!="Image":
            report["issues"].append([key,box["alt"],rect,step["bounds"]])
    delta = ImageChops.difference(Image.open(frame).convert("RGB"),Image.open(source).convert("RGB"))
    if delta.getbbox():
        report["issues"].append([key,"sizing pixels",delta.getbbox()])
    report["sizing"][key] = dict(bounds=actual,native=digest(frame),difference=delta.getbbox())
(app/"results.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine, len(report["cases"]), report["issues"])
sys.exit(int(bool(report["issues"])))
