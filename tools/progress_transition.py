"""Replay the Gallery editor and measure its live line goal against React."""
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
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="transition-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
times = [0, 50, 100, 150, 200, 250, 300, "reset"]


def compare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    steps = [{"click":"Textarea"}, {"click":"Meeting notes"}, {"type":"A"},
             {"advanceMs":300}, {"inspect":"Line goal"}, {"key":"Enter"}, {"inspect":"Line goal"}]
    for time in times:
        if time == "reset":
            steps.extend([{"click":"Clear notes"},{"inspect":"Line goal"}])
        elif time:
            steps.append({"advanceMs":50})
        steps.append({"screenshot": (root / f"{key}-{time}.png").as_posix()})
    scenario = root / (key + ".json")
    scenario.write_text(json.dumps(steps))
    result = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--engine", "native",
                             "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                             "--motion", motion, "--scenario", scenario, "--json"], capture_output=True)
    (root / (key + ".trace.json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert result.returncode == 0 and data["ok"], str(data["diagnostics"])[:500]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(steps) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    entries = [s for s in data["steps"] if s["action"] == "inspect"]
    assert [s["semantics"]["valueNow"] for s in entries] == [1,2,0]
    box = entries[0]["layoutBounds"]
    assert all(s["layoutBounds"] == box for s in entries)
    x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
    for time in times:
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        m = 4*scale
        area = native.crop((x-m,y-m,x+w+m,y+h+m))
        assert web.size == area.size
        diff = ImageChops.difference(web,area)
        diff.save(root / (sample + ".diff.png"))
        r,g,b = diff.split()
        delta = ImageChops.lighter(ImageChops.lighter(r,g),b)
        fraction = sum(delta.histogram()[9:]) / (area.width*area.height)
        # The fill is blue and the unfilled rail neutral in both themes.
        ink = [i for i in range(w) if (lambda rgb: rgb[2]-rgb[0]>32)(area.getpixel((m+i,m+h//2)))]
        width = (max(ink)+1)/scale if ink else 0
        error = abs(width-meta["width"])
        report["cases"][sample] = dict(width=width, css=meta["width"], edge=error,
            fraction=fraction, peak=delta.getextrema()[1], exact=sum(delta.histogram()[1:]))
        if error>1 or fraction>0.01:
            report["issues"].append(sample)
    (root / "report.json").write_text(json.dumps(report,indent=2))
    print(key,len(steps),len(report["issues"]),flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        for motion in ("no-preference","reduce"):
            compare(theme,scale,motion)
if report["issues"]:
    print(report["issues"][:3])
    sys.exit(1)
