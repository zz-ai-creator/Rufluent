"""Replay the stable Table recordings and retain strict differences."""
import hashlib
import json
from pathlib import Path
import sys
from gallery_pixels import regions as score_regions
from visual_matrix import VisualMatrix, region_from_crop

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
fixtures = {
    "--providers": ("Contexts.rv", "table-contexts-"),
    "": ("App.rv", "tables-"),
    "--sort": ("Sort.rv", "table-sort-"),
    "--layout": ("Layout.rv", "table-layout-"),
    "--avatars": ("Avatars.rv", "cell-avatars-"),
    "--actions": ("Actions.rv", "cell-actions-"),
}
mode = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] in fixtures else ""
filename, prefix = fixtures[mode]
cell_actions = mode == "--actions"
sorting = mode == "--sort"
avatars = mode == "--avatars"
layout = avatars or mode == "--layout"
single = sorting or cell_actions
argv = sys.argv[1:4] + sys.argv[5 if mode else 4:]
if "--legacy" in argv:
    raise SystemExit("Unpinned table recordings are archived. Capture a new pinned matrix.")
matrix = VisualMatrix("tables", argv, prefix=prefix.rstrip("-"))
reference = matrix.args.reference
entry = Path("examples/tables/src") / filename
report = matrix.report
roles = {"table": "Table", "tr": "Row", "th": "ColumnHeader", "td": "Cell"}


def edges(r):
    return r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]


def collect(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / (key + ".json")).read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    expected = [None, [85,76], [256,117], [632,466], 332, 640]
    if sorting:
        expected = [None, "Tab", "Enter", "Space", "Tab", "Enter", "Shift+Tab", "Tab", "Tab",
                    [85,34], {"click":[85,34]}, {"click":[260,34]}, {"click":[500,34]}, [632,466]]
    if cell_actions:
        expected = [None, [52,70], [600,70], {"click":[600,70]}, [52,118], [632,466],
                    "Tab", "Shift+Tab", "Enter", "Space", "Tab", "Enter", "Tab",
                    [600,115], {"click":[600,115]}, [632,466]]
        assert states[-1]["log"] == "History PPPSS."
        assert [s["items"][0]["opacity"] for s in states] == list("0111000111000000")
        assert all(s["items"][2]["opacity"] == "1" for s in states)
    assert [s["action"] for s in states] == expected
    actions, checks = [], []
    for i, state in enumerate(states):
        shot = state["shot"]
        assert state["frames"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        action = state["action"]
        if isinstance(action, list):
            actions.append({"pointerMove": action})
        elif isinstance(action, str):
            actions.append({"key": action})
        elif isinstance(action, dict):
            actions.extend({event: action["click"]} for event in ("pointerMove", "pointerDown", "pointerUp"))
        elif action:
            actions.append({"setViewport": {"width":action, "height":480, "scale":scale}})
        focus = state.get("focus")
        actions.extend([{"advanceMs":300}, {"assertFocused":{"role":"Button", "label":focus} if focus else None}])
        tables = [b for b in state["boxes"] if b["tag"] == "table"]
        expected_names = ["File actions"] if cell_actions else ["Files"] if sorting else ["medium files", "small files", "extra-small files"]
        assert [b["label"] for b in tables] == expected_names
        targets = [("Table", row["label"], row) for row in tables]
        if cell_actions:
            actions.append({"assertVisible": state["log"]})
            cells = iter(n["name"] for n in state["ax"] if n["role"] == "cell")
            for row in state["boxes"]:
                if row["tag"] == "td":
                    targets.append(("Cell", next(cells), row))
            for row in state["items"]:
                if row["tag"] == "button":
                    targets.append(("Button", row["text"], row))
            assert sorted(t[1] for t in targets if t[0] == "Button") == sorted(
                n["name"] for n in state["ax"] if n["role"] == "button")
        elif sorting:
            for row in state["boxes"]:
                if row["tag"] in ("th","td"):
                    targets.append((roles[row["tag"]], row["text"], row))
            for row in state["controls"]:
                if row["tag"] == "div":
                    targets.append(("Button", row["text"], row))
            for role in ("ColumnHeader", "Cell", "Button"):
                assert sorted(t[1] for t in targets if t[0] == role) == sorted(
                    n["name"] for n in state["ax"] if n["role"] == role.lower())
        else:
            assert state["ax"] == states[0]["ax"]
        for role, label, row in targets:
            checks.append((len(actions), i, role, label, row))
            actions.append({"inspect": {"label":label, "role":role}})
        actions.append({"screenshot": (matrix.root / shot).as_posix()})
    matrix.add(key, theme, scale, [{"tree": True}, *actions], motion="reduce")
    return key, scale, states, actions, checks


def compare(data, key, scale, states, actions, checks):
    tree, *steps = data["steps"]
    assert tree["action"] == "tree" and tree["ok"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    metrics = report["cases"][key] = {"steps": 0, "boxes": 0, "maxEdge": 0, "regions": {}}
    assert [n["type"] for n in tree["elements"] if n["type"] in ("thead", "tbody")] == ["thead", "tbody"] * (1 if single else 3)
    nodes = [n for n in tree["elements"] if n["role"] in roles.values()]
    initial = [b for b in states[0]["boxes"] if b["tag"] in roles]
    assert len(nodes) == len(initial) == (13 if single else 39)
    if avatars:
        images = [n for n in tree["elements"] if n["role"] == "Image"]
        icons = [b for b in states[0]["parts"] if b["tag"] == "avatar"]
        assert len(images) == len(icons) == 6
        for node, icon in zip(images, icons):
            assert not node["accessibilityHidden"] and node["label"] == icon["label"]
            assert node["layoutBounds"]["width"] == node["layoutBounds"]["height"] == icon["width"]
            delta = max(abs(a-b) for a,b in zip(edges(icon), edges(node["layoutBounds"])))
            metrics["maxEdge"] = max(metrics["maxEdge"], delta)
            metrics["boxes"] += 1
            if delta > 1:
                report["issues"].append([key, "avatar", icon["label"], delta])
    names = iter(n["name"] for n in states[0]["ax"] if n["role"] == "cell")
    for node, box in zip(nodes, initial):
        assert node["role"] == roles[box["tag"]] and not node["accessibilityHidden"]
        assert not node["focused"]
        if node["type"] != box["tag"]:
            report["issues"].append([key, "tag", box["tag"], node["type"]])
        name = next(names) if (layout or cell_actions) and box["tag"] == "td" else box["label"] or box["text"]
        if box["tag"] != "tr" and node["label"] != name:
            report["issues"].append([key, "name", name, node["label"]])
        delta = max(abs(a-b) for a,b in zip(edges(box), edges(node["layoutBounds"])))
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        metrics["boxes"] += 1
        if delta > 1:
            report["issues"].append([key, "tree", box["tag"], box["text"], delta])
    metrics["steps"] = len(data["steps"])  # Include the initial tree action stored in the scenario.
    for idx, i, role, label, row in checks:
        step = steps[idx]
        sem = step["semantics"]
        assert (sem["role"], sem["name"], sem["accessibilityHidden"]) == (role, label, False)
        assert not sem["disabled"]
        if role == "ColumnHeader" and sem.get("ariaSort") != row["sort"]:
            report["issues"].append([key, i, label, "ariaSort", sem.get("ariaSort"), row["sort"]])
        if role == "Button":
            assert sem["focused"] == (states[i]["focus"] == label)
        # Compare visible action bounds and check centering independently of the positioning mechanism.
        measured = step["layoutBounds"]
        if cell_actions and role == "Button":
            measured = step["bounds"]
            assert measured["width"] == row["width"] and measured["height"] == row["height"]
            cell, = (box for box in states[i]["boxes"] if box["tag"] == "td" and
                     box["y"] <= row["y"] < box["y"] + box["height"] and
                     box["x"] <= row["x"] < box["x"] + box["width"])
            center = cell["y"] + cell["height"] / 2
            assert abs(measured["y"] + measured["height"] / 2 - center) <= 1
        delta = max(abs(a-b) for a, b in zip(edges(row), edges(measured)))
        metrics["boxes"] += 1
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        if delta > 1:
            report["issues"].append([key, i, label, "geometry", delta])
    for i, state in enumerate(states):
        shot = state["shot"]
        with Image.open(reference / shot) as a, Image.open(matrix.root / shot) as b:
            w,h = (332 if not single and i == 4 else 640),480
            assert a.size == b.size == (w*scale, h*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        results = metrics["regions"][i] = {}
        boxes = [{"tag":"viewport","x":0,"y":0,"width":w,"height":h}, *state["boxes"]]
        if sorting:
            boxes.extend(state["controls"])
        if cell_actions:
            boxes.extend(state["items"])
        if layout:
            assert len(state["parts"]) == (66 if avatars else 54)
            boxes.extend(state["parts"])
        regions = matrix.regions(reference / shot, scale, reference / f"{key}.json", f"/states/{i}")
        for j,row in enumerate(boxes):
            name = f'{j}-{row["tag"]}'
            x,y,r,bottom = edges(row)
            for pad in ([0,4] if (sorting and row["tag"] == "th") or (cell_actions and row["tag"] == "button") else [0]):
                region = name if not pad else name+"+4"
                area = region_from_crop(region, (x-pad, y-pad, r+pad, bottom+pad), [])
                if not pad and (row["tag"] == "tr" or (sorting and row["tag"] == "th")):
                    # The original probe is 3px inside the unpadded crop, in the
                    # first 4px that the archive reads as its focus margin.
                    area["marginProbes"] = [[x+3, (y+bottom)/2]]
                regions.append(area)
        for item in score_regions(dict(scale=scale, regions=regions), diff):
            region, over, error = item["name"], item["over8"], item["flatPeak"]
            if error is not None and error > 1:
                report["issues"].append([key, i, region, "flat", error])
            results[region] = [over, item["peak"]]
            if over * 100 > item["pixels"]:
                report["issues"].append([key, i, region, "pixels", over])
    for folder in (reference, matrix.root) if not single else ():
        with Image.open(folder / states[0]["shot"]) as a, Image.open(folder / states[-1]["shot"]) as b:
            region = (0,0,640*scale,480*scale)
            if a.convert("RGB").crop(region).tobytes() != b.convert("RGB").crop(region).tobytes():
                report["issues"].append([key,"restore",folder.name])
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)


jobs = [collect(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run(source=entry)
for job in jobs:
    compare(results[job[0]], *job)
matrix.finish()
sys.exit(int(bool(report["issues"])))
