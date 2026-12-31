"""Replay the Link reference, including native anchor and button dispatch."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import sys
from visual_matrix import VisualMatrix
from field_history import score

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("links")
root, reference, report = matrix.root, matrix.args.reference, matrix.report


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    browser = json.loads((reference / (key + ".json")).read_bytes())
    states = browser["steps"]
    assert browser["version"] == "9.75.0" and len(states) == 35
    assert len({"history" in state for state in states}) == 1
    actions, samples, frames = [{"tree": True}], [], {}
    for index, state in enumerate(states):
        if state["action"]:
            actions.append(state["action"])
        assert all(event[2:] == ["click", True] for event in state["log"])
        history = "".join(event[0][0] for event in state["log"])
        actions.append({"assertVisible": f"Clicks {history}|end"})
        if "history" in state:
            assert state["history"]["text"] == f"Clicks {history}|end"
        assert len(state["rows"]) == 10
        for row in state["rows"]:
            samples.append((index, row, len(actions)))
            actions.append({"inspect": {"label": row["name"], "role": row["role"].capitalize()}})
        if state.get("frame"):
            name = state["frame"]
            frames[name] = (index, state)
            source = reference / f"{key}-{name}.png"
            assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
            actions.append({"screenshot": (root / source.name).as_posix()})
    assert len(frames) == 8 and history == "GEEGT"
    matrix.add(key, theme, scale, actions)
    return key, scale, states, actions, samples, frames


def compare(data, key, scale, states, actions, samples, frames):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    elements = data["steps"][0]["elements"]
    controls = [el for el in elements if el["role"] in ("Button", "Link")]
    assert len(controls) == 10
    for el, row in zip(controls, states[0]["rows"], strict=True):
        assert (el["label"], el["type"]) == (row["name"], row["tag"].lower())
        if el.get("href") != row["href"]:
            report["issues"].append([key, row["name"], "href", el.get("href"), row["href"]])
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for index, row, pos in samples:
        step = data["steps"][pos]
        sem = step["semantics"]
        label = row["name"]
        expected = dict(name=label, disabled=row["disabled"], focused=row["focused"],
                        role=row["role"].capitalize(), accessibilityHidden=False)
        for field, value in expected.items():
            if sem.get(field) != value:
                report["issues"].append([key, index, label, field, sem.get(field), value])
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row)))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, index, label, "bounds", edge])
    for name, (index, state) in frames.items():
        source = reference / f"{key}-{name}.png"
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == (240 * scale, 400 * scale)
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        score(matrix, reference, key, scale, source, f"/steps/{index}/frames", state, diff)
        regions = case["regions"][name] = {}
        for row in state["rows"]:
            x, y, r, end = edges(row)
            area = context_bounds(diff.size, scale, (x, y, r, end), 4)
            region = diff.crop(area)
            count = sum(region.histogram()[9:])
            regions[row["name"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1]]
            if count > region.width * region.height * .01:
                report["issues"].append([key, name, row["name"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


plans = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
