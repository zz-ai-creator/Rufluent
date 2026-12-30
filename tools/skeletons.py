"""Compare skeleton groups and animated surfaces with frozen Chrome frames."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="skeletons-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    times = [1, 3000] if motion == "reduce" else [0, 250, 500, 750, 1500, 2250, 3000]
    actions = json.loads(Path("examples/skeletons/test.json").read_bytes())
    tree = subprocess.run([cli, "tree", "-p", "rufluent-skeletons", "--engine", "native",
                           "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                           "--motion", motion, "--json"], capture_output=True)
    (root / (key + ".tree.json")).write_bytes(tree.stdout)
    ui = json.loads(tree.stdout)
    assert tree.returncode == 0 and ui["ok"], ui["diagnostics"]
    # Each item wraps one leaf effect. Tree element IDs start at one.
    parents = {node["parent"] for node in ui["structure"]}
    items = {node["parent"] + 1 for node in ui["structure"] if node["id"] not in parents}
    boxes = [el for el in ui["elements"] if el["id"] in items]
    assert len(boxes) == 8 and all(el["role"] is None and el["busy"] is None for el in boxes)
    previous = 0
    for time in times:
        if time:
            actions.append({"advanceMs": time - previous})
        previous = time
        actions.append({"screenshot": (root / f"{key}-{time}.png").as_posix()})
    scenario = root / (key + ".json")
    scenario.write_text(json.dumps(actions))
    result = subprocess.run([cli, "test", "-p", "rufluent-skeletons", "--engine", "native",
                             "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                             "--motion", motion, "--scenario", scenario, "--json"], capture_output=True)
    (root / (key + ".trace.json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    assert result.returncode == 0 and data["ok"], str(data["diagnostics"])[:500]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    steps = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(steps) == 4
    for time in times:
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (256 * scale, 320 * scale)
        diff = ImageChops.difference(web, native)
        diff.save(root / (sample + ".diff.png"))
        r, g, b = diff.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        outside = maximum.copy()
        rows = report["cases"][sample] = []
        for step, row in zip(steps, meta["rows"], strict=True):
            sem = step["semantics"]
            assert sem["role"] == "ProgressBar" and sem["name"] == row["label"], sem
            assert sem["busy"] is True and row["busy"] == "true" and not sem["accessibilityHidden"] and not sem["focused"]
            assert [sem.get("value" + field) for field in ("Min", "Max", "Now")] == row["values"] == [None] * 3
            error = max(abs(a-b) for a, b in zip(edges(step["layoutBounds"]), edges(row["root"])))
            entry = {"label": row["label"], "maxEdge": error}
            if error > 1:
                report["issues"].append([sample, row["label"], "layout", error])
            rows.append(entry)
        assert len(meta["items"]) == 8
        for i, item in enumerate(meta["items"]):
            error = max(abs(a-b) for a, b in zip(edges(boxes[i]["layoutBounds"]), edges(item["box"])))
            if error > 1:
                report["issues"].append([sample, i, "layout", error])
            rect = tuple(round(n * scale) for n in edges(item["box"]))
            region = maximum.crop(rect)
            assert region.width > 0 and region.height > 0
            outside.paste(0, rect)
            hist = region.histogram()
            over = sum(hist[9:])
            rows.append({"item": i, "maxEdge": error, "different": sum(hist[1:]), "over": over, "peak": region.getextrema()[1]})
            if over > region.width * region.height * .01:
                report["issues"].append([sample, i, "pixels", over])
        if outside.getextrema()[1] > 1:
            report["issues"].append([sample, "outside", sum(outside.histogram()[2:])])
    (root / "report.json").write_text(json.dumps(report,indent=2))
    print(key,len(actions),len(report["issues"]),flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        for motion in ("no-preference","reduce"):
            compare(theme,scale,motion)
if report["issues"]:
    print(report["issues"][:3])
    sys.exit(1)
