"""Measure nested menu motion when a viewport change selects a different side."""
import json
from itertools import product

from PIL import Image, ImageChops

from gallery_pixels import check_viewport, regions
from menu_direction import text_lines
from menu_popup_direction import SEND, SUBTITLE, native_boxes
from menu_popup_motion import above_boxes, above_lines, edges
from visual_matrix import VisualMatrix, digest


TIMES = (0, 50, 100, 200, 300, 400)
PATHS = ((900, 720, 590, 720, 900, 590), (590, 720, 900, 720, 590, 900))
FIELDS = ("x", "y", "width", "height")


def close_box(a, b):
    # DOMRect coordinates are float32, including the separately measured union.
    return all(abs(x - y) < 0.0001 for x, y in zip(a, b, strict=True))


def panel(width, rtl):
    """The settled child rectangle for this reference fixture."""
    left = width / 2 - (90 if rtl else 48)
    if width == 590:
        return "top", left - 81, -1
    if (width == 720) != rtl:
        return "left-start", left - 295, 109
    return "right-start", left + 133, 109


def boxes(state):
    return [state["panel"], *(label["box"] for label in state["labels"])]


def relative(box, origin):
    x, y, w, h = box
    return [x - origin[0], y - origin[1], w, h]


def line_boxes(state):
    """Keep measured fragment edges even when the DOM union was rounded."""
    result = []
    for i, run in enumerate(state["runs"]):
        fragments = run["fragments"]
        x = min(f["x"] for f in fragments)
        y = min(f["y"] for f in fragments)
        right = max(f["x"] + f["width"] for f in fragments)
        bottom = max(f["y"] + f["height"] for f in fragments)
        measured = [x, y, right - x, bottom - y]
        assert close_box(measured, [run["box"][k] for k in FIELDS])
        lines = text_lines(dict(run, box=dict(zip(FIELDS, measured, strict=True))))
        assert len(lines) == (2 if i == 1 else 1)
        for j, line in enumerate(lines):
            result.append((f"text/{i}/line-{j}", [line[k] for k in FIELDS]))
    return result


def check_reference(ref, theme, scale, mode, widths):
    rtl = mode in (1, 2)
    direction = "rtl" if rtl else "ltr"
    assert ref["version"] == "9.75.0" and ref["chrome"].startswith("159.")
    assert (ref["theme"], ref["scale"], ref["mode"]) == (theme, scale, mode)
    assert ref["dir"] == direction and ref["local"] == ("rtl" if mode % 2 else "ltr")
    assert (ref["open"], ref["close"]) == (("ArrowLeft", "ArrowRight") if rtl else ("ArrowRight", "ArrowLeft"))
    assert ref["setup"] == ["Tab"] + ["Enter"] * mode + ["Tab"]
    assert tuple(ref["widths"]) == widths and widths in PATHS
    assert len(ref["timing"]) == 2
    for effect in ref["timing"]:
        assert effect["delay"] == 0 and effect["duration"] == 400
        assert effect["easing"].replace(" ", "") == "cubic-bezier(0,0,0,1)"
    schedule = [(0, "after", widths[0])]
    for i, ms in enumerate(TIMES[1:]):
        schedule.extend([(ms, "before", widths[i]), (ms, "after", widths[i+1])])
    first = ref["states"][0]
    above_lines(first)
    initial = boxes(first) + [b for _, b in line_boxes(first)]
    for state, (ms, stage, width) in zip(ref["states"], schedule, strict=True):
        assert (state["ms"], state["stage"], state["width"]) == (ms, stage, width)
        assert state["focus"] == "Mail" and state["dir"] == direction
        assert state["time"] == [ms, ms]
        assert [l["label"] for l in state["labels"]] == ["Mail", SEND + SUBTITLE, SUBTITLE, "F4"]
        for a, b in zip(first["runs"], state["runs"], strict=True):
            assert (a["text"], a["font"]) == (b["text"], b["font"])
        side, x, y = panel(width, rtl)
        assert state["side"] == side
        dx, dy = {"left-start": (1, 0), "right-start": (-1, 0), "top": (0, 1)}[side]
        assert state["axis"] == [f"{dx}px", f"{dy}px"]
        t = (ms / 400) ** (1/3)
        progress = t*t*(3-2*t)
        assert abs(state["opacity"] - progress) < 1e-5
        distance = 10*(1-progress)
        assert close_box(state["panel"], [x + dx*distance, y + dy*distance, 300, 110])
        current = boxes(state) + [b for _, b in line_boxes(state)]
        for a, b in zip(initial, current, strict=True):
            assert close_box(relative(a, first["panel"]), relative(b, state["panel"]))


def collect(matrix, theme, scale, mode, widths):
    key = f"{theme}-{scale}-{mode}-{widths[0]}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    check_reference(ref, theme, scale, mode, widths)

    def resize(width):
        return {"setViewport": {"width": width, "height": 360, "scale": scale}}

    actions = [resize(widths[0]), *({"key": k} for k in ref["setup"] + ["Enter"])]
    actions.extend([{"advanceMs": 500}, {"assertFocused": "Share"}, {"key": ref["open"]}])
    previous = 0
    for state in ref["states"]:
        ms, stage = state["ms"], state["stage"]
        if stage == "before":
            actions.append({"advanceMs": ms - previous})
        elif ms:
            actions.append(resize(state["width"]))
        previous = ms
        name = f"{key}-{stage}-{ms}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        actions.extend([{"assertFocused": "Mail"}, {"tree": True}, {"screenshot": (matrix.root / name).as_posix()}])
    actions.extend([{"key": ref["close"]}, {"advanceMs": 500}, {"assertFocused": "Share"}])
    matrix.add(key, theme, scale, actions, motion="no-preference")
    return key, source, ref["states"], scale, actions


def plan(matrix):
    return [collect(matrix, *args) for args in product(("light", "dark"), (1, 2), range(4), PATHS)]


def layout_boxes(tree):
    focus, groups = native_boxes(tree, child=True)
    assert focus == "Mail"
    caption = SEND + SUBTITLE
    return [groups["panels"]["Mail" + caption + "F4"], groups["labels"]["Mail"],
            groups["labels"][caption], groups["subtitle"][SUBTITLE], groups["labels"]["F4"]]


def settled_boxes(state):
    _, x, y = panel(state["width"], state["dir"] == "rtl")
    return [[x+dx, y+dy, w, h] for dx, dy, w, h in (relative(b, state["panel"]) for b in boxes(state))]


def compare(matrix, result, key, source, states, scale, actions):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(s["ok"] and list(a) == [s["action"]] for a, s in zip(actions, steps, strict=True))
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    frames = []
    issues = matrix.report["issues"]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        name = f"{key}-{state['stage']}-{state['ms']}.png"
        web, native = source.parent / name, matrix.root / name
        with Image.open(web) as a, Image.open(native) as b:
            assert a.size == b.size == (state["width"] * scale, 360 * scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        x, y, w, h = state["panel"]
        probes = [[round((x+w-8)*scale)/scale, round((y+h-9)*scale)/scale]]
        zones.append(dict(name="panel", box=state["panel"], probes=probes))
        zones.extend(dict(name=row["label"], box=row["box"], probes=[]) for row in state["labels"])
        zones.extend(dict(name=k, box=b, probes=[]) for k, b in line_boxes(state))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for row, measured, expected, placed, drawn in zip(
                metrics[:5], boxes(state), settled_boxes(state), layout_boxes(tree), above_boxes(tree), strict=True):
            target = edges(measured, scale)
            actual = edges(drawn, scale)
            row.update(expected=target, actual=actual, layout=placed, settled=expected)
            if not close_box(placed, expected):
                issues.append([key, i, row["name"], "layout", expected, placed])
            if target != actual:
                issues.append([key, i, row["name"], "paint", target, actual])
        for row in metrics:
            if row["flagged"]:
                issues.append([key, i, row["name"], "pixels", row["over8"], row["flatPeak"]])
        frames.append(dict(stage=state["stage"], ms=state["ms"], width=state["width"], regions=metrics,
                           viewport=check_viewport(diff, issues, key, i)))
    matrix.report["cases"][key] = dict(steps=len(steps), frames=frames)


def run():
    matrix = VisualMatrix("menus", prefix="menu-child-transition")
    jobs = plan(matrix)
    results = matrix.run(source="examples/menus/src/PopupChild.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(results), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
