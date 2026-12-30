"""Compare the scalable Fluent chevron with RIcon, including decorative states."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="icons-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
fixture = Path("examples/icons")
paths = re.findall(r'<path fill="currentColor" d="([^"]+)"', (fixture/"src/App.rv").read_text())


def compare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / f"{key}.json").read_bytes())
    assert browser["version"] == "9.75.0" and browser["iconsVersion"] == "2.0.344"
    states = browser["states"]
    assert list(states) == ["rest", "changed", "back"]
    args = ["-p", "rufluent-icons", "--engine", "native", "--ruvis-path", renderer,
            "--theme", theme, "--scale", str(scale), "--json"]

    def run(command, *extra):
        proc = subprocess.run([cli, command, *args, *extra], capture_output=True)
        (root / f"{key}.{command}.json").write_bytes(proc.stdout)
        data = json.loads(proc.stdout)
        assert proc.returncode == 0 and data["ok"], str(data["diagnostics"])[:500]
        assert not data["requiresVm"] and data["behavior"] == "rust"
        return data

    icons = [e for e in run("tree")["elements"] if e["type"] == "span"]
    edges = []
    for el, row in zip(icons, states["rest"]["rows"], strict=True):
        assert el["accessibilityHidden"] == row["hidden"] and not el["focused"]
        assert (el["label"] or None) == row["name"]
        assert (el["role"] or None) == ("Image" if row["role"] == "img" else None)
        box = el["layoutBounds"]
        for axis, extent in (("x", "width"), ("y", "height")):
            edges.extend([abs(box[axis]-row[axis]),
                          abs(box[axis]+box[extent]-row[axis]-row[extent])])
    actions = []
    for i, action in enumerate(json.loads((fixture/"test.json").read_bytes())):
        actions.append(action)
        if i in (3, 8, 10):
            state = {3:"rest", 8:"changed", 10:"back"}[i]
            actions.append({"screenshot": (root / f"{key}-{state}.png").as_posix()})
    scenario = root / f"{key}.json"
    scenario.write_text(json.dumps(actions))
    steps = run("test", "--scenario", scenario)["steps"]
    assert len(steps) == len(actions) and all(s["ok"] for s in steps)
    case = report["cases"][key] = {"maxEdge": max(edges), "steps": len(actions), "regions": {}}
    if max(edges) > 1:
        report["issues"].append([key, "geometry", max(edges)])
    for phase, state in states.items():
        rows = state["rows"]
        assert paths == [r["path"] for r in rows]
        name = f"{key}-{phase}.png"
        web, actual = (Image.open(folder / name).convert("RGB") for folder in (reference, root))
        assert actual.size == web.size == (288*scale, 144*scale)
        r, g, b = ImageChops.difference(actual, web).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        regions = case["regions"][phase] = []
        for i, row in enumerate(rows):
            x, y, w, h = (row[k] for k in ("x","y","width","height"))
            area = tuple(round(v*scale) for v in (x-4,y-4,x+w+4,y+h+4))
            for image in (web, actual):
                tile = image.crop(area)
                assert any(a != b for a, b in tile.getextrema()), (key, phase, i, "missing ink")
            region = diff.crop(area)
            hist = region.histogram()
            count = sum(hist[9:])
            regions.append([sum(hist[1:]), count, region.getextrema()[1]])
            if count > region.width * region.height * .01:
                report["issues"].append([key, phase, i, "pixels", count])
        if phase == "changed":
            # Clearing primaryFill must restore the exact inherited 32px glyph.
            for image in (web, actual):
                def glyph(index):
                    row = rows[index]
                    x, y = row["x"], row["y"]
                    assert row["width"] == row["height"] == 32
                    return image.crop(tuple(round(v * scale) for v in (x,y,x+32,y+32))).tobytes()
                assert glyph(3) == glyph(5)
        strip = actual.crop((0,0,288*scale,60*scale)).tobytes()
        if phase == "rest":
            original = strip
        else:
            assert (strip == original) == (phase == "back")
    print(key, max(edges), len(report["issues"]), flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        compare(theme, scale)
(root/"report.json").write_text(json.dumps(report, indent=2))
sys.exit(int(bool(report["issues"])))
