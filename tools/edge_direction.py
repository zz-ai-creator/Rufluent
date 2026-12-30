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


def measure(nodes, k, row, direction):
    # Anchor each sample to its semantic root, including the three identical picker controls.
    matches = {
        "fui-Card": "Group", "fui-Listbox": "ListBox" if k == 4 else "Menu",
        "fui-Table": "Table", "fui-TagPickerControl": "ComboBox",
    }
    roots = [i for i, n in enumerate(nodes) if n["role"] == matches[row["kind"]]]
    result = []

    def check(name, web, local, *, rendered=False):
        box = local["bounds" if rendered else "layoutBounds"]
        delta = max(abs(a-b) for a, b in zip(edges(web["box"]), edges(box)))
        result.append((name, delta))

    def parts(name):
        return [p for p in row["parts"] if p["kind"] == "fui-" + name]

    if k < 4:
        assert len(roots) == 4
        card = nodes[roots[k]:roots[k]+6]
        check("card", row, card[0])
        check("preview", parts("CardPreview")[0], card[1 if k % 2 == 0 else 3])
        check("caption", next(p for p in row["parts"] if p["kind"] == "div" and p["text"]),
              card[3 if k % 2 == 0 else 1])
    elif k < 6:
        assert len(roots) == 1
        check("list", row, nodes[roots[0]])
        options = [i for i, n in enumerate(nodes) if n["role"] == ("Option" if k == 4 else "MenuItemCheckbox")]
        assert len(options) == 2
        for idx, option, mark in zip(options, parts("Option"), parts("Option__checkIcon"), strict=True):
            assert nodes[idx]["label"] == option["text"] and nodes[idx+1]["type"] == "span"
            check(option["text"], option, nodes[idx])
            check(option["text"] + " mark", mark, nodes[idx+1])
    elif k == 6:
        assert len(roots) == 1
        check("table", row, nodes[roots[0]])
        check("cell", parts("TableCell")[0], next(n for n in nodes if n["role"] == "Cell"))
        idx, = (i for i, n in enumerate(nodes) if n["role"] == "Button" and n["label"] == "Edit")
        # Use projected bounds for the former translated action container too.
        check("actions", parts("TableCellActions")[0], nodes[idx-1], rendered=True)
        check("edit", parts("Button")[0], nodes[idx], rendered=True)
    else:
        assert len(roots) == 3
        idx = roots[k-7]
        check("control", row, nodes[idx-1])
        check("picker", parts("TagPickerButton")[0], nodes[idx])
        check("arrow", parts("TagPickerControl__expandIcon")[0], nodes[idx+2])
        check("icon", parts("Icon")[0], nodes[idx+3])
        run, = row["runs"]
        assert nodes[idx+1]["label"] == run["text"]
        # The native span fills the content box. Compare the aligned edge of the text.
        side = 2 if direction == "rtl" else 0
        result.append(("label edge", abs(edges(run["box"])[side] - edges(nodes[idx+1]["layoutBounds"])[side])))
    return result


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
        starts = [t for t, n in enumerate(nodes) if n["role"] == "Group"][::4] + [len(nodes)]
        assert len(starts) == 4 and nodes[3]["label"] == "Reverse"
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == 10
            column = nodes[starts[j]:starts[j+1]]
            for k, row in enumerate(rows):
                assert row["dir"] == (state["direction"], "ltr", "rtl")[j]
                bounds = measure(column, k, row, state["direction"])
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
    matrix = VisualMatrix("cards", prefix="edge-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/cards/src/Edges.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
