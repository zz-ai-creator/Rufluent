"""Verify the native select contract, projected options and field appearance."""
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
matrix = VisualMatrix("selects")
root, reference, report = matrix.root, matrix.args.reference, matrix.report
# The browser waits for finite transitions before every capture (stable.cjs).
# Keep pre-transition traces replayable at their original timestamps.
settle_ms = 200
if matrix.args.recheck and not any(
    "advanceMs" in action for action in json.loads((root / "light-1.json").read_bytes())
):
    settle_ms = 0
report["settleMs"] = settle_ms


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    states = json.loads((reference / f"{key}.json").read_bytes())["states"]
    assert len({"history" in state for state in states.values()}) == 1
    fixture = json.loads(Path("examples/selects/test.json").read_bytes())
    actions, samples = [], []
    assert len(states) == 10 and len(fixture) == 18
    for index, (name, state) in enumerate(states.items()):
        if index:
            actions.extend(fixture[2*index-2:2*index])
            if settle_ms:
                actions.append({"advanceMs": settle_ms})
        assert len(state["rows"]) == 11
        for row in state["rows"]:
            samples.append((name, row, len(actions)))
            actions.append({"inspect": {"label": row["label"], "role": "Select"}})
        if "history" in state:
            actions.append({"assertVisible": state["history"]["text"]})
        actions.append({"screenshot": (root / f"{key}-{name}.png").as_posix()})
        if name in ("reject", "retry"):
            trace = "IcC" if name == "reject" else "IcCIcC"
            actions.append({"assertVisible": f"Trace {trace}|end"})
    popup = json.loads(Path("examples/selects/popup.json").read_bytes())
    actions.extend(popup)
    matrix.add(key, theme, scale, actions)
    return key, scale, states, actions, samples, popup


def compare(data, key, scale, states, actions, samples, popup):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for name, row, index in samples:
        step = data["steps"][index]
        sem = step["semantics"]
        label = row["label"]
        expected = {field: row[field] for field in ("disabled", "focused", "required")}
        expected.update(role="Select", name=label, invalid=row["invalid"] == "true",
                        value={"a":"Alpha", "c":"Charlie", "":"Automatic"}[row["value"]])
        for field, value in expected.items():
            if sem[field] != value:
                report["issues"].append([key, name, label, field, sem[field], value])
        edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row)))
        case["maxEdge"] = max(case["maxEdge"], edge)
        if edge > 1:
            report["issues"].append([key, name, label, "bounds", edge])
    opened, disabled, picked, dismissed = [
        step["semantics"] for step in data["steps"][-len(popup):] if step["action"] == "inspect"
    ]
    assert opened["expanded"] and opened["focused"] and opened["value"] == "Alpha"
    assert disabled["role"] == "Option" and disabled["disabled"] and not disabled["focused"]
    assert all(not state["expanded"] and state["focused"] and state["value"] == "Charlie"
               for state in (picked, dismissed))
    case["popup"] = [opened, disabled, picked, dismissed]
    for name, state in states.items():
        source = reference / f"{key}-{name}.png"
        assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == (272 * scale, 540 * scale)
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        score(matrix, reference, key, scale, source, f"/states/{name}/frames", state, diff)
        regions = case["regions"][name] = {}
        for row in state["rows"]:
            x, y, r, end = edges(row)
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
