"""Verify the native switch contract, caption association and sampled CSS transitions."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("switches")
root, reference, report = matrix.root, matrix.args.reference, matrix.report


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def prepare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    states = json.loads((reference / (key + ".json")).read_bytes())["states"]
    assert states["reject"]["events"] == [["Before", True], ["Rejected", True], ["Rejected", True]]
    actions, samples = [], []

    def record(name):
        state = states[name]
        assert len(state["rows"]) == 9
        if "curves" in state:
            assert len(state["curves"]) == 14
            assert all(abs(c["duration"] - (200 if motion == "no-preference" else .01)) < .00001
                       for c in state["curves"])
        for row in state["rows"]:
            samples.append((name, row, len(actions)))
            for role in ("Switch", "Label"):
                actions.append({"inspect": {"label": row["label"], "role": role}})
        actions.append({"tree": True})
        actions.append({"screenshot": (root / f"{key}-{name}.png").as_posix()})

    record("rest")
    for direction in ("on", "off"):
        if "reverse" in states["rest"]:
            x, y, r, bottom = edges(states["rest"]["reverse"]["box"])
            center = [(x+r)/2, (y+bottom)/2]
            actions.extend({event: center} for event in ("pointerMove", "pointerDown", "pointerUp"))
            actions.append({"pointerMove": [1, 1]})
        else:
            actions.append({"click": "Reverse"})
        for time in (0, 50, 100, 150, 200):
            if time:
                actions.append({"advanceMs": 50})
            record(direction + str(time))
    # Return focus to the viewport after driving the external model control.
    actions.extend({event: [300, 510]} for event in ("pointerMove", "pointerDown", "pointerUp"))
    actions.append({"assertFocused": None})
    fixture = json.loads(Path("examples/switches/test.json").read_bytes())
    start = 0
    for name, stop in (("focus", 2), ("before", 5), ("locked", 11), ("reject", 16)):
        for action in fixture[start:stop]:
            if action == {"click": "Before"}:
                x, y, right, bottom = edges(states[name]["rows"][2]["caption"])
                point = [round((x+right)/2), round((y+bottom)/2)]
                actions.extend({event: point} for event in ("pointerMove", "pointerDown", "pointerUp"))
            else:
                actions.append(action)
        record(name)
        start = stop
    assert len(fixture) == start and len(states) == 15
    matrix.add(key, theme, scale, actions, motion)
    return key, scale, actions, samples, states


def compare(data, key, scale, actions, samples, states):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "maxEdge": 0, "regions": {}}
    for name, row, index in samples:
        control, caption = data["steps"][index:index+2]
        sem = control["semantics"]
        label = row["label"]
        assert caption["semantics"]["name"] == label
        assert caption["semantics"]["labelFor"] == sem["elementId"] and sem["elementId"]
        expected = {p: row[p] for p in ("required", "focused", "checked")}
        expected.update(name=label, role="Switch", disabled=row["disabled"] or row["ariaDisabled"] == "true")
        for prop, value in expected.items():
            if sem[prop] != value:
                report["issues"].append([key, name, label, prop, sem[prop], value])
        for step, part in ((control, "input"), (caption, "caption")):
            edge = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]), edges(row[part])))
            case["maxEdge"] = max(case["maxEdge"], edge)
            if edge > 1:
                report["issues"].append([key, name, label, part, step["layoutBounds"], row[part]])
    trees = iter(s["elements"] for a, s in zip(actions, data["steps"]) if "tree" in a)
    for name, state in states.items():
        elements = next(trees)
        source = reference / f"{key}-{name}.png"
        assert state["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        a, b = (Image.open(p).convert("RGB") for p in (root / source.name, source))
        assert a.size == b.size == (320 * scale, 560 * scale)
        red, green, blue = ImageChops.difference(a, b).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        zones = matrix.regions(source, scale, reference / (key + ".json"), f"/states/{name}/frames")
        regions = case["regions"][name] = {}
        if "reverse" in state:
            assert state["reverse"]["focus"] == name.startswith(("on", "off"))
            assert not state["status"]["focus"]
            button, = [e for e in elements if e["role"] == "Button" and e["label"] == "Reverse"]
            status, = [e for e in elements if (e.get("text") or "").startswith("Events ")]
            assert not button["disabled"] and not button["accessibilityHidden"]
            assert status["type"] == "span" and not status["accessibilityHidden"]
            total = sum(diff.histogram()[9:])
            if total * 100 > diff.width * diff.height:
                report["issues"].append([key, name, "viewport", "pixels", total])
            for part, node, text in (("reverse", button, button["label"]), ("status", status, status["text"])):
                ref = state[part]
                if text != ref["text"] or node["focused"] != ref["focus"]:
                    report["issues"].append([key, name, part, "content or focus", text, node["focused"]])
                box = ref["box"]
                edge = max(abs(i-j) for i, j in zip(edges(node["layoutBounds"]), edges(box)))
                case["maxEdge"] = max(case["maxEdge"], edge)
                if edge > 1:
                    report["issues"].append([key, name, part, "edge", edge])
                x, y, r, end = edges(box)
                tile = diff.crop(context_bounds(diff.size, scale, (x, y, r, end), 4))
                probes = []
                if part == "reverse":
                    cx, cy = (x+r)/2, (y+end)/2
                    probes = [(x, cy), (r-1/scale, cy), (cx, y), (cx, end-1/scale), (cx, y+5)]
                zones.append(dict(name=part, box=[x, y, r-x, end-y], probes=probes))
                flat = max((diff.getpixel((int(i*scale), int(j*scale))) for i,j in probes), default=0)
                count = sum(tile.histogram()[9:])
                regions[part] = [sum(tile.histogram()[1:]), count, tile.getextrema()[1], flat]
                if flat > 1 or count * 100 > tile.width * tile.height:
                    report["issues"].append([key, name, part, "pixels", count, flat])
        for row in state["rows"]:
            left, top, right, bottom = zip(*(edges(row[p]) for p in ("root", "caption", "input")))
            box = (min(left)-4, min(top)-4, max(right)+4, max(bottom)+4)
            region = diff.crop(tuple(round(v*scale) for v in box))
            count = sum(region.histogram()[9:])
            x, y, r, end = edges(row["track"])
            cx, cy, rx, ry = edges(row["thumb"])
            probes = [((cx+rx)/2, (cy+ry)/2), ((x+r)/2, y+.5), ((x+r)/2, y+1.5)]
            zones.append(dict(name=row["label"], box=[min(left), min(top), max(right) - min(left),
                                                       max(bottom) - min(top)], probes=probes))
            flat = max(diff.getpixel((int(i*scale), int(j*scale))) for i,j in probes)
            regions[row["label"]] = [sum(region.histogram()[1:]), count, region.getextrema()[1], flat]
            if flat > 1:
                report["issues"].append([key, name, row["label"], "samples", flat])
            if count > region.width * region.height * .01:
                report["issues"].append([key, name, row["label"], "pixels", count])
    print(key, case["maxEdge"], len(report["issues"]), flush=True)


plans = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        for motion in ("no-preference", "reduce"):
            plans.append(prepare(theme, scale, motion))
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(report["issues"])))
