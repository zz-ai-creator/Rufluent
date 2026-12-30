"""Compare skeleton groups and animated surfaces with frozen Chrome frames."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, static_template_order


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def item_boxes(tree):
    # Each placeholder owns one effect. The effect can be entirely clipped.
    nodes = {n["template"]: n for n in static_template_order(tree)}
    headers = [n for n in nodes.values() if n["role"] == "ProgressBar"]
    assert [n["label"] for n in headers] == ["Profile", "Details", "Preview", "Nested"]
    template = 2  # window, page, then the ungrouped first item
    boxes = []
    for count in (1, 2, 2, 1, 2):
        if boxes:
            assert nodes[template]["role"] == "ProgressBar"
            template += 1
        for _ in range(count):
            item = nodes[template]
            assert item["type"] == "div" and item["role"] is None and item["busy"] is None
            boxes.append(item)
            template += 2
    assert max(nodes) < template and len(boxes) == 8
    return boxes


def plan(matrix, theme, scale, motion):
    root = matrix.root
    key = f"{theme}-{scale}-{motion}"
    times = [1, 3000] if motion == "reduce" else [0, 250, 500, 750, 1500, 2250, 3000]
    actions = json.loads(Path("examples/skeletons/test.json").read_bytes())
    previous = 0
    for time in times:
        if time:
            actions.append({"advanceMs": time - previous})
        previous = time
        actions.append({"tree": True})
        actions.append({"screenshot": (root / f"{key}-{time}.png").as_posix()})
    matrix.add(key, theme, scale, actions, motion)
    return key, scale, times, actions


def compare(matrix, data, key, scale, times, actions):
    root, reference, report = matrix.root, matrix.args.reference, matrix.report
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    steps = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(steps) == 4
    trees = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    for time, tree in zip(times, trees, strict=True):
        boxes = item_boxes(tree)
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (256 * scale, 320 * scale)
        diff = ImageChops.difference(web, native)
        diff.save(matrix.out / (sample + ".diff.png"))
        r, g, b = diff.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        outside = maximum.copy()
        zones = matrix.regions(source, scale, reference / (sample + ".json"), "/frames")
        zones.append(dict(name="viewport", box=[0, 0, web.width / scale, web.height / scale]))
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
            zones.append(dict(name=f"item-{i}", box=[item["box"][k] for k in ("x", "y", "width", "height")]))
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
        areas = regions(dict(regions=zones, scale=scale), maximum)
        report.setdefault("regions", {})[sample] = areas
        for area in areas:
            if area["flagged"]:
                report["issues"].append([sample, area["name"], "expanded", area["over8"]])
    print(key, len(actions), len(report["issues"]), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("skeletons")
    jobs = [plan(matrix, theme, scale, motion) for theme in ("light", "dark")
            for scale in (1, 2) for motion in ("no-preference", "reduce")]
    results = matrix.run()
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print(matrix.report["issues"][:3])
    raise SystemExit(int(bool(matrix.report["issues"])))
