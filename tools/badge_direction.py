"""Compare icon placement across provider changes and local writing directions."""
from context_regions import context_bounds
import json
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"] and states[0] == states[2]
    actions, start = [], []
    for i, state in enumerate(states):
        if i:
            actions.append({"click": "Reverse"})
        start.append(len(actions))
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
        actions.extend({"inspect": r["label"]} for r in state["rows"] if r["label"])
    matrix.add(key, theme, scale, actions)
    return key, source, states, start, scale, actions


def compare(matrix, result, key, source, states, start, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    for i, (state, offset) in enumerate(zip(states, start, strict=True)):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        web, native = [Image.open(p).convert("RGB") for p in (path, matrix.root / path.name)]
        assert web.size == native.size == (340 * scale, 580 * scale)
        r, g, b = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        nodes = steps[offset]["elements"]
        icons = [j for j, node in enumerate(nodes) if node["type"] == "span" and node["accessibilityHidden"]]
        assert len(icons) == len(state["rows"]) == 42
        font_steps = iter(steps[offset+2:offset+26])
        frame = []
        for index, (row, j) in enumerate(zip(state["rows"], icons, strict=True)):
            label = row["label"]
            badge, slot, mark = nodes[j-2:j+1]
            assert row["hidden"] == "true" and row["tabIndex"] == -1
            assert row["direction"] == [state["direction"], "ltr", "rtl"][index//14]
            assert badge["type"] == slot["type"] == "div"
            assert not any(n["role"] or n["focused"] for n in (badge, slot, mark))
            stroke = nodes[j+(2 if label else 1)]
            assert stroke["accessibilityHidden"] and stroke["layoutBounds"] == badge["layoutBounds"]
            font = None
            if label:
                text = next(font_steps)
                assert nodes[j+1]["label"] == text["label"] == label and text["action"] == "inspect"
                font = {k: text["style"][k] for k in row["font"]}
                if font != row["font"]:
                    issues.append([key, i, index, "font", font, row["font"]])
            deltas = [max(abs(a-b) for a, b in zip(edges(actual["layoutBounds"]), edges(row[field])))
                      for actual, field in ((badge, "box"), (slot, "icon"), (mark, "icon"))]
            x, y, right, bottom = edges(row["box"])
            assert 4 <= x < right <= 336 and 4 <= y < bottom <= 576
            crop = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
            ix, iy, ir, ib = edges(row["icon"])
            cx, cy = (x+right)/2, (y+bottom)/2
            probes = [(x, cy), (right-1/scale, cy), (cx, y), (cx, bottom-1/scale), ((ix+ir)/2, (iy+ib)/2)]
            flat = max(diff.getpixel((round(a*scale), round(b*scale))) for a, b in probes)
            count, area = sum(crop.histogram()[9:]), crop.width * crop.height
            frame.append(dict(label=label, edges=deltas, font=font, flat=flat, over8=count,
                              area=area, peak=crop.getextrema()[1]))
            zones.append(dict(name=f"{index+1} {label or 'icon'}", box=[x,y,right-x,bottom-y], probes=probes))
            if max(deltas) > 1 or flat > 1 or count*100 > area:
                issues.append([key, i, index, label, deltas, flat, count, area])
        assert next(font_steps, None) is None
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("badges", prefix="badge-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/badges/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
