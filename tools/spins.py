"""Verify the native spin editor, stepping actions, range and appearance."""
from context_regions import context_bounds
import argparse
import hashlib
import json
from pathlib import Path
import sys

from gallery_regions import collect
from visual_matrix import VisualMatrix

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(allow_abbrev=False)
parser.add_argument("cli")
parser.add_argument("renderer")
parser.add_argument("reference")
parser.add_argument("accessibility", type=Path)
parser.add_argument("--recheck")
args = parser.parse_args()
argv = [args.cli, args.renderer, args.reference]
if args.recheck:
    argv.extend(["--recheck", args.recheck])
matrix = VisualMatrix("spins", argv)
root, reference, report = matrix.root, matrix.args.reference, matrix.report
# stable.cjs waits for finite transitions. Preserve the original clock for archived traces.
settle = not args.recheck or any("advanceMs" in action for action in
                                 json.loads((root / "light-1.json").read_bytes()))
accessibility = args.accessibility


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / f"{key}.json").read_bytes())
    states = browser["states"]
    ax = json.loads((accessibility / f"{key}.json").read_bytes())
    assert ax["browser"] == browser["browser"] and ax["pointer"] == browser["pointer"]
    assert ax["version"] == browser["version"] == "9.75.0"
    assert list(states) == list(ax["states"])
    assert len({"history" in state for state in states.values()}) == 1
    for name, state in states.items():
        assert state.get("history") == ax["states"][name].get("history")
        for field in ("rows", "requests"):
            assert state[field] == ax["states"][name][field]
    fixture = json.loads(Path("examples/spins/test.json").read_bytes())
    actions, samples = [], []
    stops = [0,1,2,3,4,5,6,7,8,12,15,17,18]
    assert len(states) == len(stops) and len(fixture) == stops[-1]
    start = 0
    for (name, state), stop in zip(states.items(), stops):
        actions.extend(fixture[start:stop])
        start = stop
        assert len(state["rows"]) == 10
        for row in state["rows"]:
            samples.append((name, row, len(actions)))
            actions.append({"inspect": {"label": row["label"], "role": "SpinButton"}})
            for button in row["buttons"]:
                actions.append({"inspect": {"label": button["label"], "role": "Button"}})
        if "history" in state:
            assert len(state["history"]) == 2
            for line in state["history"]:
                actions.append({"assertVisible": line["text"]})
        if settle:
            actions.append({"advanceMs": 300})
        actions.append({"screenshot": (root / f"{key}-{name}.png").as_posix()})
    actions.append({"assertVisible": "Trace 3.25,3.25,|end"})
    pointer = []
    for button in states["rest"]["rows"][0]["buttons"]:
        point = [button["x"] + button["width"]/2, button["y"] + button["height"]/2]
        for action in ("pointerDown","pointerUp"):
            actions.append({action: [int(v) for v in point]})
            pointer.append(len(actions))
            actions.append({"inspect":"Quantity"})
    matrix.add(key, theme, scale, actions)
    return key, scale, browser, ax, actions, pointer, samples


def compare(data, key, scale, browser, ax, actions, pointer, samples):
    states = browser["states"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    values = [data["steps"][i]["semantics"]["value"] for i in pointer]
    assert values == [entry[0] for entry in browser["pointer"]], values
    case["pointer"] = values
    case["accessibility"] = {name: state["ax"] for name,state in ax["states"].items()}
    for name, state in states.items():
        for row, entry in zip(state["rows"], ax["states"][name]["ax"], strict=True):
            assert entry["name"] == row["label"]
    for name, row, index in samples:
        for offset, target in enumerate([row, *row["buttons"]]):
            step = data["steps"][index+offset]
            sem = step["semantics"]
            label = target["label"]
            expected = dict(name=label, disabled=target["disabled"])
            if not offset:
                entry, = [r for r in case["accessibility"][name] if r["name"] == label]
                expected.update(accessibleValueNow=entry["value"], accessibleValueText=entry["text"])
                expected.update({field:row[field] for field in
                                 ("focused","readOnly","value","valueMin","valueMax","valueNow")})
            for field, value in expected.items():
                if sem.get(field) != value:
                    report["issues"].append([key,name,label,field,sem.get(field),value])
            bounds = target if offset else row["input"]
            edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]),edges(bounds)))
            case["maxEdge"] = max(case["maxEdge"], edge)
            if edge > 1:
                report["issues"].append([key,name,label,"bounds",edge])
    for name, state in states.items():
        source = reference / f"{key}-{name}.png"
        assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == (272 * scale, 512 * scale)
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        zones = matrix.regions(source, scale, reference / f"{key}.json", f"/states/{name}/frames")
        recorded, skipped = collect(state, *a.size, scale)
        assert not skipped and len(recorded) == 40 + len(state.get("history", []))
        zones.extend(recorded)
        if "history" in state:
            areas = {"frame": diff}
            for label, line in zip(("Trace", "Limit"), state["history"], strict=True):
                x, y, right, bottom = edges(line)
                assert 0 <= x < right <= 272 and 0 <= y < bottom <= 512
                areas[label] = diff.crop(tuple(round(v * scale) for v in (x, y, right, bottom)))
            for label, area in areas.items():
                count = sum(area.histogram()[9:])
                if count > area.width * area.height * .01:
                    report["issues"].append([key, name, label, "pixels", count])
        regions = case["regions"][name] = {}
        for row in state["rows"]:
            x, y, r, end = edges(row["root"])
            region = diff.crop(context_bounds(diff.size, scale, (x, y, r, end), 4))
            count = sum(region.histogram()[9:])
            regions[row["label"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1]]
            if count > region.width * region.height * .01:
                report["issues"].append([key, name, row["label"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


plans = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
