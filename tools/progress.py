"""Compare determinate and indeterminate progress with frozen Chrome frames."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="progress-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
times = (0, 750, 1500, 2250, 3000)


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    actions = json.loads(Path("examples/progress/test.json").read_bytes())
    for time in times:
        if time:
            actions.append({"advanceMs": 750})
        actions.append({"screenshot": (root / f"{key}-{time}.png").as_posix()})
    scenario = root / (key + ".json")
    scenario.write_text(json.dumps(actions))
    result = subprocess.run([cli, "test", "-p", "rufluent-progress", "--engine", "native",
                             "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                             "--motion", motion, "--scenario", scenario, "--json"], capture_output=True)
    (root / (key + ".trace.json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert result.returncode == 0 and data["ok"], str(data["diagnostics"])[:500]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    steps = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(steps) == 9
    for time in times:
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (272 * scale, 196 * scale)
        diff = ImageChops.difference(web, native)
        diff.save(root / (sample + ".diff.png"))
        r, g, b = diff.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        outside = maximum.copy()
        rows = report["cases"][sample] = []
        for step, row in zip(steps, meta["rows"], strict=True):
            sem = step["semantics"]
            assert sem["role"] == "ProgressBar" and sem["name"] == row["label"]
            assert not sem["focused"]
            for field in ("min", "max", "now"):
                actual = sem.get("value" + field.title())
                expected = None if row[field] is None else float(row[field])
                if actual != expected:
                    report["issues"].append([sample, row["label"], field, actual, expected])
            error = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]),edges(row)))
            x,y,right,bottom = edges(row)
            region = tuple(round(n * scale) for n in (x-4,y-4,right+4,bottom+4))
            area = maximum.crop(region)
            outside.paste(0,region)
            fraction = sum(area.histogram()[9:]) / (area.width * area.height)
            # Only determinate fills are flat. Check their interior and uncovered track.
            flat = []
            if row["now"] is not None:
                split = x + row["bar"]["width"]
                for start,end in [(x,split),(split,right)]:
                    if end-start >= 8:
                        flat.append(maximum.getpixel((round((start+end)*scale/2),int((y+bottom)*scale/2))))
            entry = dict(label=row["label"],edge=error,flatPeak=max(flat,default=None),
                         exact=sum(area.histogram()[1:]),peak=area.getextrema()[1],fraction=fraction)
            rows.append(entry)
            if error>1 or fraction>0.01 or max(flat,default=0)>1:
                report["issues"].append([sample,entry])
        if outside.getbbox():
            report["issues"].append([sample,"outside",sum(outside.histogram()[1:])])
    (root / "report.json").write_text(json.dumps(report,indent=2))
    print(key,len(actions),len(report["issues"]),flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        for motion in ("no-preference","reduce"):
            compare(theme,scale,motion)
if report["issues"]:
    print(report["issues"][:3])
    sys.exit(1)
