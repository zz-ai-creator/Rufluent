"""Check both ends of the moving selection line against paused Chrome transitions."""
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
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="tab-motion-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def extent(strip, vertical):
    # Only the blue selection indicator crosses this strip. Pending rules are neutral.
    points = [y if vertical else x for x in range(strip.width) for y in range(strip.height)
              if strip.getpixel((x, y))[2] - strip.getpixel((x, y))[0] > 32]
    return (min(points), max(points) + 1) if points else None


def compare(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    assert [(s["index"], s["time"]) for s in states] == [
        (i, t) for i in (2, 0, 7, 6) for t in (0, 50, 100, 150, 225, 300)]
    actions, frames = [], []
    for s in states:
        i, t = s["index"], s["time"]
        assert s["transition"]["duration"] == 300
        assert s["transition"]["easing"] == "cubic-bezier(0.1, 0.9, 0.2, 1)"
        name = f"{key}-{i}-{t}.png"
        assert s["hashes"] == [hashlib.sha256((reference / name).read_bytes()).hexdigest()] * 5
        actions.append({"clickAt": s["point"]} if not t else {"advanceMs": t - previous})
        previous = t
        label = s["geometry"]["value"]
        actions.append({"assertFocused": label})
        frames.append((len(actions), name, s))
        actions.extend([{"inspect": label}, {"screenshot": (out / name).as_posix()}])
    scenario = out / f"{key}.json"
    scenario.write_text(json.dumps(actions, indent=2))
    p = subprocess.run([cli, "test", "examples/tabs/src/Motion.rv", "--engine", "native",
                        "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                        "--motion", "no-preference", "--scenario", scenario, "--json"], capture_output=True)
    (out / f"{key}.trace.json").write_bytes(p.stdout)
    data = json.loads(p.stdout)
    assert not p.returncode and data["ok"], str(data["diagnostics"])[:420]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(actions) and all(step["ok"] for step in data["steps"])
    for step, name, state in frames:
        sem = data["steps"][step]["semantics"]
        assert sem["role"] == "Tab" and sem["selected"] and sem["focused"]
        x, y, w, h = state["transition"]["list"]
        vertical = state["index"] >= 6
        bounds = (x, y, x+3, y+h) if vertical else (x, y+h-2, x+w, y+h)
        rect = tuple(round(value * scale) for value in bounds)
        images = [Image.open(directory / name).convert("RGB") for directory in (reference, out)]
        assert all(image.size == (400 * scale, 320 * scale) for image in images)
        strips = [image.crop(rect) for image in images]
        # Record rasterization beyond the strip without changing the predefined gate.
        pad_x, pad_y = (scale, 0) if vertical else (0, scale)
        expanded = rect[0]-pad_x, rect[1]-pad_y, rect[2]+pad_x, rect[3]+pad_y
        red, green, blue = ImageChops.difference(*(im.crop(expanded) for im in images)).split()
        expanded_over = sum(ImageChops.lighter(red, ImageChops.lighter(green, blue)).histogram()[9:])
        expected, actual = [extent(strip, vertical) for strip in strips]
        assert expected
        delta = max(abs(a-b) for a, b in zip(expected, actual)) / scale if actual else None
        r, g, b = ImageChops.difference(*strips).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        over = sum(diff.histogram()[9:])
        report["cases"][name] = dict(expected=expected, actual=actual, edge=delta,
                                     over=over, peak=diff.getextrema()[1], outsideOver=expanded_over-over)
        if delta is None or delta > 1 or over > diff.width * diff.height * .01:
            report["issues"].append(name)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, len(actions), len(report["issues"]), flush=True)


for theme in ("light", "dark"):
    for scale in (1, 2):
        compare(theme, scale)
sys.exit(int(bool(report["issues"])))
