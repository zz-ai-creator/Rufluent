"""Compare native range semantics, live requests and visuals with Fluent Slider."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix
from context_regions import visible_crop
from helper_controls import compare_helpers, shot_trees
from slider_geometry import compare_parts, edges

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("sliders")
root, reference, report = matrix.root, matrix.args.reference, matrix.report


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / f"{key}.json").read_bytes())
    states = browser["steps"]
    assert browser["version"] == "9.75.0" and len(states) == 33
    actions, samples, frames, history = [], [], {}, []
    trace = ""
    for index, state in enumerate(states):
        action = state["action"]
        if action:
            if "pointerDown" in action or "clickAt" in action:
                actions.append({"pointerMove": action.get("pointerDown") or action["clickAt"]})
            actions.append(action)
        assert state["log"][:len(history)] == history
        events = state["log"][len(history):]
        history = state["log"]
        if events and events[0][1] == "input":
            name, _, value, kind = events.pop(0)
            assert kind == "Event" and events.pop(0) == [name, "request", value, "input"]
            trace = f"U{value}I{value}"
        for name, event, value, kind in events:
            assert event == "change" and kind == "Event"
            trace += f"C{value}"
        actions.append({"assertVisible": f"Events {len(history)} {trace}|end"})
        assert len(state["rows"]) == 7
        for row in state["rows"]:
            samples.append((index, row, len(actions)))
            actions.append({"inspect": {"label": row["label"], "role": "Slider"}})
        if state.get("frame"):
            name = state["frame"]
            frames[name] = (index, state)
            source = reference / f"{key}-{name}.png"
            assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
            actions.append({"tree": True})
            actions.append({"screenshot": (root / source.name).as_posix()})
    assert len(frames) == 10 and len(history) == 62
    matrix.add(key, theme, scale, actions)
    return key, scale, actions, samples, frames


def compare(data, key, scale, actions, samples, frames):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    trees = shot_trees(actions, data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for index, row, pos in samples:
        step = data["steps"][pos]
        sem = step["semantics"]
        label = row["label"]
        expected = dict(name=label, disabled=row["disabled"], focused=row["focused"],
                        orientation=row["orientation"], valueNow=row["value"],
                        valueMin=row["min"], valueMax=row["max"])
        for field, value in expected.items():
            if sem.get(field) != value:
                report["issues"].append([key, index, label, field, sem.get(field), value])
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row["input"])))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, index, label, "bounds", edge])
    for name, (index, state) in frames.items():
        source = reference / f"{key}-{name}.png"
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == (272 * scale, 464 * scale)
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        zones = matrix.regions(source, scale, reference / (key + ".json"), f"/steps/{index}/frames")
        compare_helpers(report, source, state, trees, scale, diff, zones)
        case.setdefault("parts", {})[name] = compare_parts(
            trees[source.name], state["rows"], scale, diff, zones, report["issues"], source.stem)
        regions = case["regions"][name] = {}
        for row in state["rows"]:
            x, y, r, end, width, height = edges(row["root"])
            zones.append(dict(name=row["label"], box=[x, y, width, height]))
            region = visible_crop(diff, tuple(round(v*scale) for v in (x-4,y-4,r+4,end+4)))
            count = sum(region.histogram()[9:])
            regions[row["label"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1]]
            if count > region.width * region.height * .01:
                report["issues"].append([key, name, row["label"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


plans = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        plans.append(prepare(theme, scale))
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
