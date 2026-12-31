"""Compare native checkbox and radio state and geometry with React and inspect rendered regions."""
from context_regions import context_bounds
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from gallery_regions import collect
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
parser.add_argument("--radio", action="store_true")
parser.add_argument("--separate-clicks", action="store_true",
                    help="Supplementary run with consecutive single clicks outside the double-click interval")
options, args = parser.parse_known_args()
radio = options.radio
package, role = ("radios", "Radio") if radio else ("checkboxes", "Checkbox")
matrix = VisualMatrix(package, args, prefix=package+"-single" if options.separate_clicks else None)
root, reference, report = matrix.root, matrix.args.reference, matrix.report
if options.separate_clicks:
    report["separateClicks"] = True


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    trace = json.loads((reference / (key + ".json")).read_bytes())
    states = trace["states"]
    if radio:
        assert list(states) == ["rest", "focus", "skip", "wrap", "next", "controlled", "reject", "override", "standalone"]
        assert states["standalone"]["events"] == [
            ["format", "csv"], ["format", "pdf"], ["size", "s"], ["mode", "edit"],
            ["mode", "edit"], ["archive", "recent"], ["separate", "other"]]
        boundaries = (0, 2, 4, 6, 8, 10, 14, 16, 21)
    else:
        assert trace["nativeEvents"] == [["input", True], ["change", True]]
        assert states["skip"]["events"] == [
            ["Updates", True], ["Partial", True], ["Before", True], ["Locked", True], ["Locked", True]]
        assert list(states) == ["rest", "focus", "checked", "resolved", "before", "reject", "skip"]
        boundaries = (0, 2, 4, 10, 12, 15, 17)
    fixture = json.loads((Path("examples") / package / "test.json").read_bytes())
    groups = []
    actions = []
    samples = []
    captions = []
    assert len({"history" in meta for meta in states.values()}) == 1
    start = 0
    for state, stop in zip(states, boundaries, strict=True):
        rows = states[state]["rows"]
        assert len(rows) == 11
        for index in range(start, stop):
            action = fixture[index]
            if "click" in action:
                # Separate Playwright click() calls each send clickCount=1.
                # Preserve the default timing as an independent double-click case.
                if options.separate_clicks and index and fixture[index-1] == action:
                    actions.append({"advanceMs": 5001})
                label = action["click"]
                row = next(r for r in rows if r["label"] == label)
                box = row["caption" if label in ("Before", "Edit") else "input"]
                x, y, right, bottom = edges(box)
                point = [round((x + right) / 2), round((y + bottom) / 2)]
                actions.extend({event: point} for event in ("pointerMove", "pointerDown", "pointerUp"))
            else:
                actions.append(action)
        start = stop
        if radio:
            assert len(states[state]["groups"]) == 4
            for group in states[state]["groups"]:
                groups.append((state, group, len(actions)))
                actions.append({"inspect": {"label": group["name"], "role": "RadioGroup"}})
        for row in rows:
            samples.append((state, row, len(actions)))
            actions.append({"inspect": {"label": row["label"], "role": role}})
            if row["caption"]:
                captions.append((state, row, len(actions)))
                actions.append({"inspect": {"label": row["label"], "role": "Label"}})
        if "history" in states[state]:
            actions.append({"assertVisible": states[state]["history"]["text"]})
        actions.append({"screenshot": (root / f"{key}-{state}.png").as_posix()})
    assert len(fixture) == start + (0 if radio else 6)
    actions.extend(fixture[start:])
    matrix.add(key, theme, scale, actions)
    return key, scale, states, actions, groups, samples, captions


def compare(data, key, scale, states, actions, groups, samples, captions):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for state, group, index in groups:
        step = data["steps"][index]
        assert step["semantics"]["name"] == group["name"] and step["semantics"]["role"] == "RadioGroup"
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(group["box"])))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, state, group["name"], "group", step["layoutBounds"], group["box"]])
    for state, row, index in samples:
        step = data["steps"][index]
        sem = step["semantics"]
        label = row["label"]
        expected = {p: row[p] for p in ("required", "focused", "disabled")}
        expected.update(name=label, role=role, checked="mixed" if row.get("mixed") else row["checked"])
        for prop, value in expected.items():
            if sem[prop] != value:
                report["issues"].append([key, state, label, prop, sem[prop], value])
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row["input"])))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, state, label, "layout", step["layoutBounds"], row["input"]])
    for state, row, index in captions:
        step = data["steps"][index]
        sem = step["semantics"]
        target = data["steps"][index-1]["semantics"]
        assert sem["role"] == "Label" and sem["name"] == row["label"]
        assert sem["labelFor"] and sem["labelFor"] == target["elementId"]
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row["caption"])))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, state, row["label"], "caption", step["layoutBounds"], row["caption"]])
    for state, meta in states.items():
        source = reference / f"{key}-{state}.png"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == ((400 * scale, 440 * scale) if radio else (320 * scale, 544 * scale))
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        regions = case["regions"][state] = {}
        zones = matrix.regions(source, scale, reference / (key + ".json"), f"/states/{state}/frames")
        recorded, _ = collect(meta, *a.size, scale)
        if "history" in meta:
            box = tuple(round(v * scale) for v in edges(meta["history"]))
            history = diff.crop(box)
            for name, area in (("history", history), ("frame", diff)):
                hits = sum(area.histogram()[9:])
                if hits > area.width * area.height * .01:
                    report["issues"].append([key, state, name, "pixels", hits])
        zones.extend(recorded)
        by_path = {item["name"].split(" ", 1)[0]: item for item in zones}
        for index, row in enumerate(meta["rows"]):
            x, y, r, bottom = edges(row["root"])
            region = diff.crop(context_bounds(diff.size, scale, (x, y, r, bottom), 4))
            count = sum(region.histogram()[9:])
            regions[row["label"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1]]
            left, top, right, end = [round(v * scale) for v in edges(row["indicator"])]
            mid_x, mid_y = (left + right) // 2, (top + end) // 2
            # The midpoint of each straight or circular edge tests the actual border paint.
            probes = [(mid_x, top), (mid_x, end - 1), (left, mid_y), (right - 1, mid_y)]
            # A rounded edge can precede the fractional CSS origin. Choose a point
            # inside both that device pixel and the actual indicator rectangle.
            ix, iy, ir, ib = edges(row["indicator"])
            points = [[(max(x / scale, ix) + min((x + 1) / scale, ir)) / 2,
                       (max(y / scale, iy) + min((y + 1) / scale, ib)) / 2] for x, y in probes]
            assert [(int(x * scale), int(y * scale)) for x, y in points] == probes
            by_path[f"/rows/{index}/indicator"]["probes"] = points
            flat = max(diff.getpixel(point) for point in probes)
            regions[row["label"]].append(flat)
            if flat > 1:
                report["issues"].append([key, state, row["label"], "border", flat])
            if count > region.width * region.height * .01:
                report["issues"].append([key, state, row["label"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


plans = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
