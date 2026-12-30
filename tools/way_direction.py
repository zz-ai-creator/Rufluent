"""Compare provider and local direction using four profiles in one native matrix."""
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, region_from_crop


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"] and states[0]["groups"] == states[2]["groups"]
    actions = [{"advanceMs": 350}]
    for i in range(3):
        if i:
            actions.extend([{"click": "Reverse"}, {"advanceMs": 350}])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, scale, actions


def edges(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    return x, y, x+w, y+h


def measure(nodes, start, k, row):
    control = nodes[start]
    box = control["layoutBounds"]
    pairs = [("control", row["box"], box)]
    if k in (1, 4, 7):
        assert control["role"] == "ListItem" and control["accessibilityHidden"]
        children = nodes[start + 1:start + 2]
    else:
        title = row["runs"][0]["text"]
        assert control["label"] == title
        assert control["role"] == ("Tab" if 9 <= k < 18 else "Link" if row["href"] else "Button")
        assert control["href"] == row["href"]
        if k in (2, 5, 8):
            assert control["current"] == "page"
        children = []
        for node in nodes[start + 1:]:
            if node["role"] or (k < 18 and node["type"] == "div" and not node["accessibilityHidden"]):
                break
            children.append(node)
            if node["text"] == title and k >= 18:
                break
        # Range is the visible glyph run, the native label also includes line leading.
        text = [n for n in children if n["text"] == title][-1]
        if k < 18:
            pairs.append(("caption-x", row["runs"][0]["box"], text["layoutBounds"]))
        else:
            assert control["expanded"] == (row["expanded"] == "true")
            pairs.append(("caption-start", row["runs"][0]["box"], text["layoutBounds"]))
    boxes = [p["box"] for p in row["parts"] if p["tag"] == "svg"]
    shapes = [n["layoutBounds"] for n in children if n["type"] == "div" and n["layoutBounds"]["height"] > 0]
    if k in (21, 22):
        shapes.reverse()
    for i, (web, local) in enumerate(zip(boxes, shapes, strict=True)):
        pairs.append((f"svg-{i}", web, local))
    if 9 <= k < 18:
        selected = row["selected"] == "true"
        assert control["selected"] == selected
        if selected:
            left, _, width, height = row["after"]
            px = lambda value: float(value.removesuffix("px"))
            expected = dict(x=row["box"]["x"] + px(left), y=row["box"]["y"] + px(row["indicator"][0]),
                            width=px(width), height=px(height))
            mark = next(n for n in reversed(children) if n["type"] == "span" and n["text"] == "")
            pairs.append(("indicator", expected, mark["layoutBounds"]))
    errors = []
    for name, web, local in pairs:
        axes = [0, 1, 2, 3]
        if name == "caption-x":
            axes = [0, 2]
        elif name == "caption-start":
            axes = [2 if row["dir"] == "rtl" else 0]
        errors.append((name, max(abs(edges(web)[axis] - edges(local)[axis]) for axis in axes)))
    return errors


def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    for i, state in enumerate(states):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (988*scale, 854*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        case.setdefault("viewport", []).append(viewport)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        assert len(state["groups"]) == 3
        frame = []
        nodes = steps[1 + i * 4]["elements"]
        controls = [n for n, el in enumerate(nodes)
                    if el["role"] in ("Button", "Link", "Tab") or
                    (el["role"] == "ListItem" and el["accessibilityHidden"])]
        assert len(controls) == 73 and nodes[controls[0]]["label"] == "Reverse"
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == 24
            for k, row in enumerate(rows):
                assert row["dir"] == (state["direction"], "ltr", "rtl")[j]
                bounds = measure(nodes, controls[1 + 24 * j + k], k, row)
                x, y, right, bottom = edges(row["box"])
                box = [x - 4, y - 4, right + 4, bottom + 4]
                crop = diff.crop(tuple(round(v * scale) for v in box))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                name = f"{j}-{k}-{row['label'] or row['text']}"
                point = [x + 1, y + 1] if k in (1, 4, 7) else [(x + right) / 2, y + 2]
                flat = diff.getpixel(tuple(round(v * scale) for v in point))
                zones.append(region_from_crop(name, box, [point], round_at_scale=scale))
                frame.append(dict(name=name, over8=count, area=area, peak=crop.getextrema()[1], edges=bounds, flat=flat))
                for reason, failed in (("layout", any(d > 1 for _, d in bounds)),
                                       ("flat", flat > 1), ("pixels", count * 100 > area)):
                    if failed:
                        issues.append([key, i, j, k, reason, count, area])
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key,"restore"])


def run():
    matrix = VisualMatrix("tabs", prefix="way-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/tabs/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
