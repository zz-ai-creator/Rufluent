"""Verify joined button edges and label direction in a single four-profile matrix."""
import argparse
import json

from PIL import Image, ImageChops
from menu_direction import text_lines
from visual_matrix import VisualMatrix, digest, region_from_crop


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def delta(first, second):
    return max(abs(a-b) for a, b in zip(edges(first), edges(second), strict=True))


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / (key + ".json")
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0"
    assert [s["direction"] for s in states] == ["ltr", "rtl", "ltr"]
    assert states[0]["groups"] == states[2]["groups"]
    actions = []
    for i in range(3):
        if i:
            actions.extend([{"click": "Reverse"}, {"advanceMs": 300}])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, scale, source, states, actions


def measure(diff, scale, node, button, icons, zones, name):
    assert node["label"] == button["label"] and node["disabled"] == button["disabled"]
    bounds = [("button", delta(button["box"], node["layoutBounds"]))]
    for icon, target in zip(icons, button["icons"], strict=True):
        bounds.append(("icon", delta(target, icon["layoutBounds"])))
    x, y, right, bottom = edges(button["box"])
    margin = [x-4, y-4, right+4, bottom+4]
    region = diff.crop(tuple(round(q*scale) for q in margin))
    mid = (x + right)/2
    middle = (y + bottom)/2
    probes = [[mid, y+2], [mid, y+0.5], [mid, bottom-0.5], [x+0.5, middle], [right-0.5, middle]]
    flat = [diff.getpixel((int(px*scale), int(py*scale))) for px, py in probes]
    zones.append(region_from_crop(name, margin, probes))
    return dict(name=name, edges=bounds, flat=max(flat), samples=flat, peak=region.getextrema()[1],
                over8=sum(region.histogram()[9:]), area=region.width*region.height)


def caption_box(button, index, *, toolbar=False):
    """Check browser line centers in the space left by the primary action icon."""
    caption = button["caption"]
    lines = text_lines(caption)
    short = index == 6 or (toolbar and index == 8)
    assert caption["align"] == "center" and len(lines) == (1 if short else 2)
    sizes = {} if toolbar else {1: ["12px", "400", "16px"], 3: ["16px", "600", "22px"]}
    assert button["font"] == sizes.get(index, ["14px", "600", "20px"])
    x, top, end, bottom = edges(button["box"])
    left, right = caption["padding"]
    x += left + 1
    end -= right + 1
    icon = caption.get("icon")
    assert bool(icon) == (1 <= index <= 4 or (toolbar and index in (7, 8)))
    stacked = toolbar and index in (1, 3, 7, 8)
    if toolbar:
        assert caption["axis"] == ("column" if stacked else "row")
        assert caption["after"] == (index in (4, 7))
    if stacked:
        # The SVG may overhang its slot. Only the slot participates in layout.
        ix, iy, ir, ib = edges(icon["box"])
        assert icon["margin"] == [0, 0] and ir - ix == ib - iy == 20
        assert (ix + ir) / 2 == (x + end) / 2
        if caption["after"]:
            assert lines[-1]["y"] + lines[-1]["height"] <= iy
            bottom -= ib - iy
        else:
            assert ib <= lines[0]["y"]
            top += ib - iy
    elif icon:
        width = icon["box"]["width"] + sum(icon["margin"])
        if (button["dir"] == "ltr") != (index == 4):
            x += width
        else:
            end -= width
    for line in lines:
        assert abs(line["x"] + line["width"]/2 - (x+end)/2) <= 1/64
    if short:
        x, _, end, _ = edges(lines[0])
    height = float(button["font"][2].removesuffix("px")) * len(lines)
    return dict(x=x, y=(top+bottom-height)/2, width=end-x, height=height), lines


def detail(diff, scale, box, zones, name):
    x, y, right, bottom = edges(box)
    margin = [x-4, y-4, right+4, bottom+4]
    crop = diff.crop(tuple(round(q*scale) for q in margin))
    zones.append(region_from_crop(name, margin, []))
    return dict(name=name, edges=[], flat=0, peak=crop.getextrema()[1],
                over8=sum(crop.histogram()[9:]), area=crop.width*crop.height)


def compare(matrix, result, key, scale, source, states, actions, *, wrapping=False, primary=False,
            message_actions=False, toolbar=False):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[], viewport=[])
    issues = matrix.report["issues"]
    for i, state in enumerate(states):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == ((796 if message_actions else 760)*scale, (700 if toolbar else 620)*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        case["viewport"].append(viewport)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        nodes = steps[i*4]["elements"]
        ids = [idx for idx, node in enumerate(nodes) if node["role"] == "Button"]
        count = 9 if toolbar else 7 if wrapping else 12
        sides = 1 if primary else 2
        assert len(ids) == 1 + 3*count*sides and nodes[ids[0]]["label"] == "Reverse"
        frame = []
        assert len(state["groups"]) == 3
        for j, group in enumerate(state["groups"]):
            assert len(group) == count
            for k, row in enumerate(group):
                assert len(row["buttons"]) == sides
                for side, button in enumerate(row["buttons"]):
                    assert button["dir"] == (state["direction"], "ltr", "rtl")[j]
                    start = ids[1 + (j*count + k)*sides + side]
                    icons = [nodes[start+2]] if side or button["icons"] else []
                    name = f"{j}-{k}-{button['label']}"
                    item = measure(diff, scale, nodes[start], button, icons, zones, name)
                    frame.append(item)
                    if wrapping:
                        assert button["disabled"] == (k == 5)
                        if not side:
                            long_width, short_width = (200, 96) if primary else (224, 120)
                            assert row["box"]["width"] == (short_width if k in (6, 8) else long_width)
                        parts = [(f"icon-{n}", box) for n, box in enumerate(button["icons"])]
                        if not side:
                            expected, lines = caption_box(button, k, toolbar=toolbar)
                            if toolbar and icons:
                                slot = button["caption"]["icon"]["box"]
                                item["edges"].append(("slot", delta(slot, nodes[start+1]["layoutBounds"])))
                            label = nodes[start + (3 if icons else 1)]
                            assert label["label"] == button["label"]
                            item["edges"].append(("caption", delta(expected, label["layoutBounds"])))
                            parts.extend((f"line-{n}", line) for n, line in enumerate(lines))
                        for part, box in parts:
                            region = detail(diff, scale, box, zones, f"{name}/{part}")
                            frame.append(region)
                            if region["over8"]*100 > region["area"]:
                                issues.append([key, i, j, k, side, part, "pixels"])
                    failures = [name for name, failed in (
                        ("layout", any(d > 1 for _, d in item["edges"])),
                        ("pixels", item["over8"]*100 > item["area"]),
                        ("flat", item["flat"] > 1),
                    ) if failed]
                    if failures:
                        issues.append([key, i, j, k, side, failures])
        case["frames"].append(frame)
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-2.png"):
        issues.append([key, "restore"])


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--wrapping", action="store_true")
    mode.add_argument("--primary", action="store_true")
    mode.add_argument("--message-actions", action="store_true")
    mode.add_argument("--toolbar", action="store_true")
    options, args = parser.parse_known_args()
    primary = options.primary or options.toolbar
    wrapping = options.wrapping or primary or options.message_actions
    if options.toolbar:
        package, prefix = "toolbars", "toolbar-wrapping"
    elif options.primary:
        package, prefix = "buttons", "button-wrapping"
    else:
        package = "split-buttons"
        prefix = "split-message-actions" if options.message_actions else "split-wrapping" if wrapping else "split-direction"
    matrix = VisualMatrix(package, args, prefix=prefix)
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    entry = "MessageActions" if options.message_actions else "Wrapping" if wrapping else "Direction"
    results = matrix.run(source=f"examples/{package}/src/{entry}.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job, wrapping=wrapping, primary=primary,
                message_actions=options.message_actions, toolbar=options.toolbar)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
