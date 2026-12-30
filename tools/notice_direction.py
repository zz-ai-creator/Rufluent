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


# Each tuple identifies named parts inside one fixture's flattened native tree.
# Only layout boxes are compared. Text, ordering and the SVG shape also enter
# the pixel comparison, including a four-pixel margin around each card.
PARTS = (
    {"ToastTitle": 1},
    {"ToastTitle__media": 1, "svg": 2, "ToastTitle__action": 3, "ToastTitle": 6, "ToastBody": 8, "ToastFooter": 11},
    {"ToastTitle__media": 1, "svg": 2, "ToastTitle": 3, "ToastBody": 5},
    {"ToastTitle__action": 1, "ToastTitle": 4, "ToastBody": 6},
    {"MessageBar__icon": 1, "Icon": 2, "MessageBarBody": 3, "MessageBarActions": 5},
    {"MessageBar__icon": 1, "Icon": 2, "MessageBarBody": 3},
    {"MessageBar__icon": 1, "Icon": 2, "MessageBarBody": 3, "MessageBarActions": 5},
    {"MessageBar__icon": 1, "Icon": 2, "MessageBarBody": 3, "MessageBarActions": 5},
    {"MessageBarBody": 1},
)


def measure(nodes, k, row):
    assert row["kind"] == ("fui-Toast" if k < 4 else "fui-MessageBar")
    assert nodes[0]["type"] == "div"
    if k >= 4:
        assert nodes[0]["role"] == "Group" and nodes[0]["label"] == row["runs"][0]["text"]
    parts = {p["kind"].removeprefix("fui-"): p for p in row["parts"]}
    pairs = [("root", row, nodes[0])]
    for label, index in PARTS[k].items():
        assert nodes[index]["type"] == "div"
        pairs.append((label, parts[label], nodes[index]))
    buttons = [p for p in row["parts"] if p["kind"] == "fui-Button"]
    controls = [n for n in nodes if n["role"] == "Button"]
    for button, control in zip(buttons, controls, strict=True):
        assert button["text"] == control["label"]
        pairs.append((button["text"], button, control))
    return [(name, max(abs(a-b) for a, b in zip(edges(web["box"]), edges(local["layoutBounds"]))))
            for name, web, local in pairs]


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
        assert len(nodes) == 215 and nodes[3]["label"] == "Reverse"
        starts = (7, 10, 26, 34, 43, 51, 56, 64, 72, 75)
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == len(PARTS)
            for k, row in enumerate(rows):
                assert row["dir"] == (state["direction"], "ltr", "rtl")[j]
                column = 70 * j
                bounds = measure(nodes[column + starts[k]:column + starts[k+1]], k, row)
                x, y, right, bottom = edges(row["box"])
                box = [x - 4, y - 4, right + 4, bottom + 4]
                crop = diff.crop(tuple(round(v * scale) for v in box))
                count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                name = f"{j}-{k}-{row['label'] or row['text']}"
                point = [(x + right) / 2, y + 2]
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
    matrix = VisualMatrix("toast", prefix="notice-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/toast/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
