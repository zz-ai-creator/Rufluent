"""Check Button and ToolbarButton layout across provider and local directions."""
import json

from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest, region_from_crop


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def delta(first, second):
    return max(abs(a - b) for a, b in zip(edges(first), edges(second), strict=True))


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"] and states[0] == states[2]
    actions, offsets = [], []
    for i, state in enumerate(states):
        if i:
            actions.extend([{"click": "Reverse"}, {"advanceMs": 300}])
        offsets.append(len(actions))
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
        actions.extend({"inspect": r["label"]} for group in state["groups"] for r in group if r["label"])
    matrix.add(key, theme, scale, actions)
    return key, source, scale, actions, states, offsets


def measure(diff, scale, row, nodes, index, fonts, zones, name):
    button = nodes[index]
    assert button["label"] == row["name"] and button["disabled"] == row["disabled"]
    bounds = {"button": delta(row["box"], button["layoutBounds"])}
    font = None
    if row["icon"]:
        wrapper, icon = nodes[index+1:index+3]
        assert wrapper["type"] == "span" and wrapper["accessibilityHidden"] and icon["accessibilityHidden"]
        bounds["icon"] = delta(row["icon"], icon["layoutBounds"])
    if row["label"]:
        text = nodes[index + (3 if row["icon"] else 1)]
        inspected = next(fonts)
        assert text["type"] == "span" and inspected["label"] == text["label"] == row["label"]
        assert inspected["action"] == "inspect"
        font = {k: inspected["style"][k] for k in row["font"]}
        bounds["text"] = delta(row["text"], text["layoutBounds"])
    x, y, right, bottom = edges(row["box"])
    rect = [x-4, y-4, right+4, bottom+4]
    crop = diff.crop(tuple(round(q * scale) for q in rect))
    mid, middle = (x + right) / 2, (y + bottom) / 2
    probes = [[mid, y+2], [mid, y+0.5], [mid, bottom-0.5], [x+0.5, middle], [right-0.5, middle]]
    samples = [diff.getpixel((int(px * scale), int(py * scale))) for px, py in probes]
    zones.append(region_from_crop(name, rect, probes))
    return dict(name=name, edges=bounds, font=font, flat=max(samples), samples=samples,
                peak=crop.getextrema()[1], over8=sum(crop.histogram()[9:]), area=crop.width*crop.height)


def compare(matrix, result, key, source, scale, actions, states, offsets):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[], viewport=[])
    issues = matrix.report["issues"]
    for i, (state, offset) in enumerate(zip(states, offsets, strict=True)):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (760*scale, 700*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        count = sum(diff.histogram()[9:])
        case["viewport"].append(count)
        if count*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", count])
        zones = matrix.regions(path, scale, source, f"/states/{i}/hashes")
        nodes = steps[offset]["elements"]
        buttons = [idx for idx, node in enumerate(nodes) if node["role"] == "Button"]
        assert len(buttons) == 40 and nodes[buttons[0]]["label"] == "Reverse"
        fonts = iter(steps[offset+2:offset+35])
        frame = []
        assert len(state["groups"]) == 3
        for j, group in enumerate(state["groups"]):
            assert len(group) == 13
            for k, row in enumerate(group):
                assert row["dir"] == (state["direction"], "ltr", "rtl")[j]
                item = measure(diff, scale, row, nodes, buttons[1 + j*13 + k], fonts, zones, f"{j}-{row['name']}")
                frame.append(item)
                failures = [part for part, deviation in item["edges"].items() if deviation > 1]
                if row["label"] and item["font"] != row["font"]:
                    failures.append("font")
                if item["flat"] > 1:
                    failures.append("flat")
                if item["over8"]*100 > item["area"]:
                    failures.append("pixels")
                if failures:
                    issues.append([key, i, j, k, failures])
        assert next(fonts, None) is None
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("button-icons", prefix="icon-direction")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/button-icons/src/Direction.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
