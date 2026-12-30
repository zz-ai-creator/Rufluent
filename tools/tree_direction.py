"""Tree layout, indentation and persona slots in crossed text directions."""
from collections import Counter
import json
from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop

ENTRY = "examples/tree/src/Direction.rv"
LEVELS = (1, 2, 3, 3, 2, 1)
OPEN = (True, True, None, None, False, False)
TITLES = ("Ada Lovelace", "Alan Turing", "Katherine Coleman Goble Johnson",
          "Grace Hopper", "Mary Jackson", "Archive")


def check_reference(state, direction):
    assert state["provider"] == direction and state["focus"] == "Reverse"
    reverse = direction == "rtl"
    trees = state["trees"]
    assert [tree["dir"] for tree in trees] == [direction, "ltr", "rtl"]
    for index, tree in enumerate(trees):
        rows = tree["rows"]
        assert [row["title"] for row in rows] == list(TITLES)
        assert tree["box"][2] == 312
        for row, level, expanded in zip(rows, LEVELS, OPEN, strict=True):
            indent = (level - int(expanded is not None)) * 24
            assert row["indent"] == ([0, indent] if reverse else [indent, 0])
            parts = row["parts"]
            assert ("icon" in parts) == ("svg" in parts) == (expanded is not None)
            if row["title"] == "Archive":
                continue
            assert parts["avatar"][2:] == ([24, 24] if index == 1 else [32, 32])
            assert row["padding"]["media"] == ([4, 2] if reverse else [2, 4])
            assert row["padding"]["main"] == ([4, 8] if reverse else [8, 4])
            if "description" in parts:
                assert row["padding"]["description"] == row["padding"]["main"]
        assert rows[2]["parts"]["main"][3] == (26 if index == 1 else 50)


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 1024, "height": 480}
    states = ref["states"]
    actions = [{"key": "Tab"}]
    for i, (state, direction) in enumerate(zip(states, ("ltr", "rtl", "ltr"), strict=True)):
        check_reference(state, direction)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        if i:
            actions.append({"key": "Enter"})
        actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (matrix.root/file).as_posix()}])
    assert states[0] == states[-1]
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def measure(diff, scale, manifest, name, box, node, background=False):
    x, y, w, h = box
    layout = node["layoutBounds"]
    dx, dy = layout["x"] - x, layout["y"] - y
    delta = max(abs(dx), abs(dy), abs(dx + layout["width"] - w), abs(dy + layout["height"] - h))
    points = [[x + w/2, y + 2]] if background else []
    flat = [diff.getpixel((round(a*scale), round(b*scale))) for a, b in points]
    bounds = (x-4, y-4, x+w+4, y+h+4)
    crop = diff.crop(tuple(round(v*scale) for v in bounds))
    manifest.append(region_from_crop(name, bounds, points, round_at_scale=scale))
    return dict(name=name, delta=delta, peak=crop.getextrema()[1], flat=flat,
                over8=sum(crop.histogram()[9:]), area=crop.width*crop.height)


def parts_for(nodes, row):
    parts = {"layout": nodes[1]}
    if "icon" in row["parts"]:
        # The host reports a vector root as a div inside the disclosure span.
        index = next(i for i, n in enumerate(nodes) if n["type"] == "span"
                     and i+1 < len(nodes) and nodes[i+1]["template"] == n["template"]+1
                     and nodes[i+1]["type"] == "div")
        parts.update(icon=nodes[index], svg=nodes[index+1])
    if "media" in row["parts"]:
        index, = [i for i, n in enumerate(nodes) if n["role"] == "Image"]
        assert nodes[index]["accessibilityHidden"]
        parts.update(media=nodes[index-1], avatar=nodes[index])
    for slot, text in (("main", row["title"]), ("description", row.get("description"))):
        if text:
            index, = [i for i, n in enumerate(nodes) if n["type"] == "text" and n["label"] == text]
            parts[slot] = nodes[index-1]
    assert parts.keys() == row["parts"].keys()
    return parts


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in action
               for step, action in zip(result["steps"], actions, strict=True))
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = matrix.report["cases"][key] = []
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        file = f"{key}-{i}.png"
        web = source.parent/file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (1024*scale, 480*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        # The same template ids occur in each keyed column.
        columns = [n["key"] for n in nodes if n["role"] == "Tree"]
        assert [k.split(":", 1)[1] for k in columns] == ["inherit", "ltr", "rtl"]
        order = {k: j for j, k in enumerate(columns)}
        ordered = sorted(nodes, key=lambda n: (order.get(n["key"], -1), n["template"]))
        semantic = [n for n in ordered if n["role"] in ("Button", "Tree", "TreeItem")]
        ax = [(n["role"].lower(), n["label"], n["level"], n["expanded"], n["focused"]) for n in semantic]
        if Counter(ax) != Counter(map(tuple, state["ax"])):
            issues.append([key, i, "accessibility", ax, state["ax"]])
        assert [n["label"] for n in nodes if n["focused"]] == ["Reverse"]
        ids = [n["id"] for n in semantic]
        if i and ids != frames[0]["ids"]:
            issues.append([key, i, "identity", ids])
        frame = dict(viewport=viewport, ids=ids, regions=[])
        frames.append(frame)
        manifest = matrix.regions(web, scale, source, f"/states/{i}")

        def check(name, box, node, background=False):
            area = measure(diff, scale, manifest, name, box, node, background)
            frame["regions"].append(area)
            if area["delta"] > 1 or max(area["flat"], default=0) > 1 or area["over8"]*100 > area["area"]:
                issues.append([key, i, name, area])

        button, = [n for n in semantic if n["role"] == "Button"]
        check("button", state["button"], button)
        roots = [j for j, n in enumerate(ordered) if n["role"] == "Tree"]
        for col, (tree, start, end) in enumerate(zip(state["trees"], roots, roots[1:]+[len(ordered)], strict=True)):
            check(f"tree-{col}", tree["box"], ordered[start])
            rows = [j for j in range(start+1, end) if ordered[j]["role"] == "TreeItem"]
            for j, (row, first, last) in enumerate(zip(tree["rows"], rows, rows[1:]+[end], strict=True)):
                item = ordered[first]
                label = " ".join([row["title"], row.get("description", "")]).strip()
                if (item["label"], item["level"], item["expanded"]) != (label, LEVELS[j], OPEN[j]):
                    issues.append([key, i, col, j, "row", item["label"], item["level"], item["expanded"]])
                for slot, node in parts_for(ordered[first:last], row).items():
                    check(f"{col}-{j}-{slot}", row["parts"][slot], node, slot == "layout")
    if digest(matrix.root/f"{key}-0.png") != digest(matrix.root/f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("tree", prefix="tree-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ENTRY)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
