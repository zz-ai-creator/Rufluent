"""Check all PresenceBadge sizes, statuses, custom content, focus and updates."""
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
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="presence-")).resolve()
print(root, flush=True)
subprocess.run([sys.executable, "-B", "tools/presence_paths.py", reference], check=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def compare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / (key + ".json")).read_bytes())
    states = browser["states"]
    assert browser["version"] == "9.75.0" and list(states) == ["rest", "away", "back"]

    def run(operation, *args):
        proc = subprocess.run([cli, operation, "-p", "rufluent-presence", "--engine", "native",
                               "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                               *args, "--json"], capture_output=True)
        (root / f"{key}.{operation}.json").write_bytes(proc.stdout)
        data = json.loads(proc.stdout)
        assert proc.returncode == 0 and data["ok"], str(data["diagnostics"])[:600]
        assert not data["requiresVm"] and data["behavior"] == "rust"
        return data

    elements = run("tree")["elements"]
    images = [el for el in elements if el["role"] == "Image" and not el["accessibilityHidden"]]
    assert len(images) == 99, len(images)
    case = report["cases"][key] = {"maxEdge": 0, "regions": {}}

    def geometry(actual, expected, index):
        change = max(abs(a-b) for a,b in zip(edges(actual),edges(expected)))
        case["maxEdge"] = max(case["maxEdge"], change)
        if change > 1:
            report["issues"].append([key, index, "bounds", change])

    for index, (el, row) in enumerate(zip(images, states["rest"]["rows"], strict=True)):
        assert row["role"] == "img"
        assert el["label"] == row["name"] and not el["focused"], (index, el["label"], row["name"])
        geometry(el["layoutBounds"], row, index)
    actions = []
    for name, state in states.items():
        if name == "away":
            actions.extend([{"key":"Tab"}, {"assertFocused":"Change status"}, {"key":"Space"}])
        if name == "back":
            actions.append({"key":"Enter"})
        actions.append({"inspect":{"label":"Morgan", "role":"Image"}})
        if name != "rest":
            actions.append({"assertFocused":"Change status"})
        actions.append({"screenshot":(root / f"{key}-{name}.png").as_posix()})
    scenario = root / f"{key}.json"
    scenario.write_text(json.dumps(actions))
    steps = run("test", "--scenario", scenario)["steps"]
    assert len(steps) == len(actions) and all(s["ok"] for s in steps)
    case["steps"] = len(actions)
    observed = [s for s in steps if s["action"] == "inspect"]
    for item,(name,state) in zip(observed, states.items(), strict=True):
        rows = state["rows"]
        assert rows[97]["name"] == item["semantics"]["name"] == "Morgan"
        assert not item["semantics"]["focused"]
        geometry(item["layoutBounds"], rows[97], name)
        source = reference / f"{key}-{name}.png"
        assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        actual, web = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert actual.size == web.size == (352 * scale, 552 * scale)
        # A dynamic update must paint the same glyph as its static counterpart.
        def tile(image, index):
            return image.crop(tuple(round(v * scale) for v in edges(rows[index]))).tobytes()

        for image in (actual, web):
            assert tile(image, 96) == tile(image, 24), (key, name, "default")
            assert tile(image, 97) == tile(image, 89 if name == "away" else 16), (key, name, "Morgan")
        red, green, blue = ImageChops.difference(actual, web).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        regions = case["regions"][name] = []
        for i,row in enumerate(rows):
            x,y,r,b = edges(row)
            area = tuple(round(v*scale) for v in (x-4,y-4,r+4,b+4))
            region = diff.crop(area)
            count = sum(region.histogram()[9:])
            flat = []
            for py in range(round(y*scale)+1, round(b*scale)-1):
                for px in range(round(x*scale)+1, round(r*scale)-1):
                    if all(a == z for a,z in web.crop((px-1,py-1,px+2,py+2)).getextrema()):
                        flat.append(diff.getpixel((px,py)))
            regions.append([sum(region.histogram()[1:]), count, region.getextrema()[1],
                            len(flat), max(flat, default=None)])
            if count > region.width * region.height * .01:
                report["issues"].append([key,name,i,"pixels",count])
            if flat and max(flat) > 1:
                report["issues"].append([key,name,i,"flat",max(flat)])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        compare(theme,scale)
(root / "report.json").write_text(json.dumps(report,indent=2))
sys.exit(int(bool(report["issues"])))
