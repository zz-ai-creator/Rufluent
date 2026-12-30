"""Compare modal enter, exit and replay to paused Fluent frames."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
assert len(sys.argv)==4
stages = ("enter", "exit", "reopen")
entry = ["rufluent-dialogs"]
cli, renderer, reference = map(Path, sys.argv[1:4])
Path("target/rust").mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="dialog-motion-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def compare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    times = [0, 1] if motion == "reduce" else [0, 50, 125, 200, 250]
    assert [(s["stage"], s["ms"]) for s in states] == [
        (stage, t) for stage in stages for t in times]
    actions, offsets = [], []
    for s in states:
        stage, ms = s["stage"], s["ms"]
        shot = f"{key}-{stage}-{ms}.png"
        assert s["hashes"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        if not ms:
            actions.extend({"key": k} for k in {"enter":["Tab","Enter"],"exit":["Escape"],"reopen":["Enter"]}[stage])
        else:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        ended = stage == "exit" and ms == times[-1]
        assert s["metrics"]["focus"] == "Cancel"
        actions.append({"assertFocused": "Open report" if ended else "Cancel"})
        offsets.append((len(actions), shot))
        actions.append({"assertHidden":"Cancel"} if ended else
                       {"inspect":{"label":"Save changes?","role":"Dialog"}})
        actions.append({"screenshot": (out / shot).as_posix()})
    scenario = out / f"{key}.json"
    scenario.write_text(json.dumps(actions, indent=2))
    proc = subprocess.run([cli, "test", "-p", *entry,
                           "--engine", "native", "--ruvis-path", renderer, "--theme", theme,
                           "--scale", str(scale), "--motion", motion, "--scenario", scenario, "--json"],
                          capture_output=True)
    (out / f"{key}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert data["ok"] and not proc.returncode, str(data["diagnostics"])[:500]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(actions) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "frames": {}}
    for s, (index, shot) in zip(states, offsets, strict=True):
        m = s["metrics"]
        x, y, w, h = (m[k] for k in ("x", "y", "width", "height"))
        edge = None
        if s["stage"] != "exit" or s["ms"] != times[-1]:
            box = data["steps"][index]["bounds"]
            observed = (box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"])
            projected = (math.floor(x*scale),math.floor(y*scale),math.ceil((x+w)*scale),math.ceil((y+h)*scale))
            edge = max(abs(a*scale-b) for a,b in zip(observed, projected, strict=True))
        actual, expected = [Image.open(p / shot).convert("RGB") for p in (out, reference)]
        assert actual.size == expected.size == (800*scale,520*scale)
        r, g, b = ImageChops.difference(actual, expected).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        crop = diff.crop(tuple(round(v*scale) for v in (x-4,y-4,x+w+4,y+h+4)))
        count = sum(crop.histogram()[9:])
        flat = diff.getpixel((round((x+w-8)*scale),round((y+h-9)*scale)))
        flat = max(flat, diff.getpixel((40*scale,260*scale)))
        case["frames"][shot] = [edge, count, crop.getextrema()[1], flat]
        if edge not in (None,0) or count > crop.width*crop.height*.01 or flat > 1:
            report["issues"].append([shot,edge,count,flat])
    (out / "report.json").write_text(json.dumps(report,indent=2))
    print(key, len(actions), len(report["issues"]), flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        for motion in ("no-preference","reduce"):
            compare(theme, scale, motion)
sys.exit(int(bool(report["issues"])))
