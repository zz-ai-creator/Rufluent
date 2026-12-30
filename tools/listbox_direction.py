"""Grouped options and check marks under provider and local direction changes."""
from collections import Counter
import json
from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop

ENTRY = "examples/listboxes/src/Direction.rv"
KEYS = ("Tab", "Enter", "Enter", "Tab", "ArrowDown", "Tab")
VALUES = ("A", "B", "C", "D", "I", "S", "R", "L")


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 1024, "height": 560}
    states = data["states"]
    assert dict(states[0], keyName="Enter") == states[2]
    actions = []
    for i, (state, press) in enumerate(zip(states, KEYS, strict=True)):
        direction = "rtl" if i == 1 else "ltr"
        assert state["keyName"] == press and state["provider"] == direction
        lists = state["lists"]
        assert [c["dir"] for c in lists] == [direction, direction, "ltr", "ltr", "rtl", "rtl"]
        assert [c["role"] for c in lists] == ["listbox", "menu"] * 3
        for col in range(3):
            rows = [r for c in lists[2*col:2*col+2] for r in c["rows"]]
            groups = [r for r in rows if r["kind"] == "OptionGroup"]
            assert [g["divider"] for g in groups] == [True, False, True]
            assert all(g["margin"] == "4px" for g in groups if g["divider"])
            options = [r for r in rows if r["kind"] == "Option"]
            assert len(options) == 8 and options[1]["box"][3] == 52
            assert [r["text"] for r in options if r["disabled"]] == ["Private", "System updates"]
            assert [v for v, r in zip(VALUES, options) if r["value"] == "true"] == ["B", "I", "S"]
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        actions.extend([{"key": press}, {"advanceMs": 600}, {"tree": True},
                        {"screenshot": (matrix.root/file).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def measure(diff, scale, regions, name, box, node, points=()):
    x, y, w, h = box
    delta = None
    if node:
        layout = node["layoutBounds"]
        dx, dy = layout["x"] - x, layout["y"] - y
        delta = max(abs(dx), abs(dy), abs(dx + layout["width"] - w), abs(dy + layout["height"] - h))
    bounds = (x-4, y-4, x+w+4, y+h+4)
    crop = diff.crop(tuple(round(v*scale) for v in bounds))
    flat = [diff.getpixel((round(a*scale), round(b*scale))) for a, b in points]
    regions.append(region_from_crop(name, bounds, list(points), round_at_scale=scale))
    return dict(name=name, delta=delta, flat=flat, area=crop.width*crop.height,
                over8=sum(crop.histogram()[9:]), peak=crop.getextrema()[1])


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
            assert a.size == b.size == (1024*scale, 560*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        frame = dict(viewport=viewport, regions=[])
        frames.append(frame)
        manifest = matrix.regions(web, scale, source, f"/states/{i}")

        def check(name, box, node, points=()):
            area = measure(diff, scale, manifest, name, box, node, points)
            frame["regions"].append(area)
            if ((area["delta"] or 0) > 1 or max(area["flat"], default=0) > 1
                    or area["over8"]*100 > area["area"]):
                issues.append([key, i, name, area])

        roles = ("Button", "ListBox", "Menu", "Option", "Group", "MenuItemCheckbox")
        ax = [(n["role"].lower(), n["label"], n["focused"], n["disabled"], n["selected"],
               str(n["checked"]).lower() if n["checked"] is not None else None)
              for n in nodes if n["role"] in roles]
        if Counter(ax) != Counter(map(tuple, state["ax"])):
            issues.append([key, i, "accessibility", ax, state["ax"]])
        button, = [n for n in nodes if n["role"] == "Button"]
        check("button", state["button"], button)
        columns = [n["key"] for n in nodes if n["role"] == "ListBox"]
        assert [k.split(":", 1)[1] for k in columns] == ["inherit", "ltr", "rtl"]
        for col, column in enumerate(columns):
            # Promoted focus rings can come after a later option in paint order.
            ordered = sorted((n for n in nodes if n["key"] == column), key=lambda n: n["template"])
            starts = [j for j, n in enumerate(ordered) if n["role"] in ("ListBox", "Menu")]
            assert len(starts) == 2
            for j, (start, stop) in enumerate(zip(starts, starts[1:] + [len(ordered)])):
                group = state["lists"][2*col+j]
                owner = ordered[start]
                prefix = f"{col}-{group['role']}"
                check(prefix, group["box"], owner)
                assert owner["role"].lower() == group["role"] and owner["label"] == group["name"]
                parts = []
                options = []
                for pos in range(start+1, stop):
                    n = ordered[pos]
                    if n["role"] == "Group":
                        parts.extend([("OptionGroup", n), ("OptionGroup__label", ordered[pos+1])])
                    elif n["role"] in ("Option", "MenuItemCheckbox"):
                        parts.extend([("Option", n), ("Option__checkIcon", ordered[pos+1])])
                        options.append(n)
                assert len(options) == 4
                active = owner["activeDescendant"]
                values = VALUES[4*j:4*j+4]
                title = options[values.index(active.rsplit("-", 1)[-1])]["label"] if active else None
                if title != group["active"] or owner["focused"] != group["focus"]:
                    issues.append([key, i, prefix, "active", title, group["active"], owner["focused"]])
                for k, (part, row) in enumerate(zip(parts, group["rows"], strict=True)):
                    kind, n = part
                    assert kind == row["kind"]
                    tag = f"{prefix}-{k}-{kind}"
                    check(tag, row["box"], n)
                    if kind in ("OptionGroup__label", "Option") and n["label"] != row["text"]:
                        issues.append([key, i, tag, "label", n["label"], row["text"]])
                    if kind == "Option":
                        selected = n["checked"] if j else n["selected"]
                        if selected != (row["value"] == "true") or n["disabled"] != row["disabled"]:
                            issues.append([key, i, tag, "selection", selected, n["disabled"]])
                    if row.get("divider"):
                        # Fluent draws its rule just before the 4px bottom margin.
                        x, y, w, h = row["box"]
                        top = y+h-5
                        points = [[u, top] for u in (x-4, x+w/2, x+w+3)]
                        check(tag+"-divider", (x-4, top, w+8, 1), None, points)
    if digest(matrix.root/f"{key}-0.png") != digest(matrix.root/f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("listboxes", prefix="listbox-direction")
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
