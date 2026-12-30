"""Check a root menu crossing its trigger without restarting the entrance."""
import argparse
import json
from itertools import product

from PIL import Image, ImageChops

from gallery_pixels import check_viewport, regions
from menu_child_transition import TIMES, boxes, close_box, relative
from menu_popup_edges import CAPTIONS, check_return, root_boxes
from menu_popup_motion import edges
from visual_matrix import VisualMatrix, digest


CORNER_WIDTHS = (320, 372, 370, 320, 374, 370, 372)


def anchor_x(width, rtl):
    if width == 560:
        return 368 if rtl else 96
    gap = (width - 288) / 2
    return gap if rtl else width - gap - 96


def origin(state):
    rtl = state["dir"] == "rtl"
    x = anchor_x(state.get("width", 560), rtl)
    align_right = rtl != state["placement"].endswith("-end")
    return (x - 42 if align_right else x, 34 if state["height"] == 240 else 176)


def settled_boxes(state):
    x, y = origin(state)
    return [[x+dx, y+dy, w, h] for dx, dy, w, h in (relative(b, state["panel"]) for b in boxes(state))]


def check_reference(ref, theme, scale, motion, direction, initial, *, corners=False):
    rtl = direction == "rtl"
    assert ref["version"] == "9.75.0" and ref["chrome"].startswith("159.")
    assert (ref["theme"], ref["scale"], ref["motion"]) == (theme, scale, motion)
    assert (ref["dir"], ref["initial"]) == (direction, initial)
    assert ref["setup"] == ["Tab"] * (2 if rtl else 1)
    times = (0, 1) if motion == "reduce" else TIMES
    assert len(ref["timing"]) == 2
    for effect in ref["timing"]:
        assert effect["delay"] == 0 and effect["duration"] == times[-1]
        assert effect["easing"].replace(" ", "") == "cubic-bezier(0,0,0,1)"
    height = initial
    size = 0
    first = ref["states"][0]
    for state, (ms, stage) in zip(ref["states"], product(times, ("before", "after")), strict=True):
        if stage == "after":
            height = 336 if height == 240 else 240
            size += 1
        width = CORNER_WIDTHS[size] if corners else 560
        assert state.get("width", 560) == width
        assert (state["ms"], state["stage"], state["height"]) == (ms, stage, height)
        assert (state["dir"], state["local"]) == (direction, "ltr" if rtl else "rtl")
        assert state["anchor"] == [anchor_x(width, rtl), 144, 96, 32]
        assert state["focus"] == CAPTIONS[0] and state["time"] == [ms, ms]
        assert [row["label"] for row in state["labels"]] == CAPTIONS
        above = height == 240
        align = "end" if corners and width < 372 else "start"
        assert state["placement"] == ("top-" if above else "bottom-") + align
        assert state["axis"] == ["0px", "1px" if above else "-1px"]
        t = (ms / times[-1]) ** (1/3)
        progress = t*t*(3-2*t)
        assert abs(state["opacity"] - progress) < 1e-5
        x, y = origin(state)
        assert close_box(state["panel"], [x, y + (10 if above else -10)*(1-progress), 138, 110])
        for a, b in zip(first["labels"], state["labels"], strict=True):
            for field in ("box", "text"):
                assert close_box(relative(a[field], first["panel"]), relative(b[field], state["panel"]))


def collect(matrix, theme, scale, motion, direction, initial, *, corners=False):
    key = f"{theme}-{scale}-{motion}-{direction}-{initial}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    check_reference(ref, theme, scale, motion, direction, initial, corners=corners)

    def resize(state):
        return {"setViewport": {"width": state.get("width", 560), "height": state["height"], "scale": scale}}

    actions = [resize(ref["states"][0]), *({"key": k} for k in ref["setup"] + ["Enter"])]
    previous = 0
    for state in ref["states"]:
        ms, stage = state["ms"], state["stage"]
        if stage == "after":
            actions.append(resize(state))
        elif ms:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        name = f"{key}-{stage}-{ms}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        actions.extend([{"assertFocused": CAPTIONS[0]}, {"tree": True}, {"screenshot": (matrix.root / name).as_posix()}])
    actions.extend([{"key": "Escape"}, {"advanceMs": 500}, {"tree": True}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, ref["states"], scale, actions


def plan(matrix, *, corners=False):
    return [collect(matrix, *args, corners=corners) for args in product(
        ("light", "dark"), (1, 2), ("no-preference", "reduce"), ("ltr", "rtl"), (336, 240))]


def compare(matrix, result, key, source, states, scale, actions):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(s["ok"] and list(a) == [s["action"]] for a, s in zip(actions, steps, strict=True))
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    check_return(trees.pop(), int(states[-1]["dir"] == "rtl"), states[-1]["anchor"], count=2)
    frames = []
    issues = matrix.report["issues"]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        name = f"{key}-{state['stage']}-{state['ms']}.png"
        web, native = source.parent / name, matrix.root / name
        with Image.open(web) as a, Image.open(native) as b:
            assert a.size == b.size == (state.get("width", 560) * scale, state["height"] * scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        x, y, w, h = state["panel"]
        probes = [[round((x+w-8)*scale)/scale, round((y+h-9)*scale)/scale]]
        zones.append(dict(name="panel", box=state["panel"], probes=probes))
        for field in ("box", "text"):
            zones.extend(dict(name=field+"/"+row["label"], box=row[field], probes=[]) for row in state["labels"])
        metrics = regions(dict(regions=zones, scale=scale), diff)
        layout = root_boxes(tree, bounds_key="layoutBounds")
        for row, measured, expected, placed, drawn in zip(
                metrics[:5], boxes(state), settled_boxes(state), layout, root_boxes(tree), strict=True):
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
        frames.append(dict(stage=state["stage"], ms=state["ms"], height=state["height"], regions=metrics,
                           viewport=check_viewport(diff, issues, key, i)))
    matrix.report["cases"][key] = dict(steps=len(steps), frames=frames)


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--corners", action="store_true")
    options, args = parser.parse_known_args()
    variant = "corners" if options.corners else "transition"
    matrix = VisualMatrix("menus", args, prefix="menu-root-" + variant)
    jobs = plan(matrix, corners=options.corners)
    entry = "PopupCorners" if options.corners else "PopupResize"
    results = matrix.run(source=f"examples/menus/src/{entry}.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(results), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
