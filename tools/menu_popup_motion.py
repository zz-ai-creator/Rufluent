"""Measure submenu entrance, including a wrapped child that opens above its anchor."""
import argparse
import json
import math

from PIL import Image, ImageChops

import menu_popup_direction as direction
from gallery_pixels import check_viewport, regions
from menu_popup_direction import SEND, SUBTITLE, native_boxes, visual_lines
from visual_matrix import VisualMatrix, digest


def edges(box, scale):
    x, y, width, height = box
    return (math.floor(x * scale), math.floor(y * scale),
            math.ceil((x + width) * scale), math.ceil((y + height) * scale))


def above_lines(state):
    runs = state["runs"]
    assert [r["text"] for r in runs] == ["Mail", SEND, SUBTITLE, "F4"]
    assert [r["font"] for r in runs] == [[14, 400, 20], [14, 400, 20], [10, 400, 14], [12, 400, 20]]
    title = dict(state["labels"][1], dir=state["dir"])
    return visual_lines(state, 1, title)


def check_above(ref, duration):
    """Check recorded geometry without rounding the partly offscreen panel."""
    rtl = ref["dir"] == "rtl"
    ax, ay, aw, ah = ref["anchor"]
    assert [ax, ay, aw, ah] == [210 if rtl else 252, 109, 128, 32]
    final = ref["states"][-1]
    assert final["box"] == [ax + aw/2 - 150, ay - 110, 300, 110]
    slots = [row["box"] for row in final["labels"]]
    _, (x, y, w, h), subtitle, shortcut = slots
    assert h == 54 and subtitle == [x+2, y+40, w-4, 14]
    assert shortcut[1] + shortcut[3]/2 == y + h/2
    lines = above_lines(final)
    for state in ref["states"]:
        assert state["placement"] == "top"
        # For cubic-bezier(0,0,0,1), time is the cube of the curve parameter.
        t = (state["ms"] / duration) ** (1 / 3)
        progress = t*t*(3 - 2*t)
        assert abs(state["opacity"] - progress) < 1e-5
        dy = 10 * (1 - progress)
        actual = [state["box"]] + [row["box"] for row in state["labels"]]
        settled = [final["box"], *slots]
        for (name, line), (other, end) in zip(above_lines(state), lines, strict=True):
            assert name == other
            actual.append([line[k] for k in ("x", "y", "width", "height")])
            settled.append([end[k] for k in ("x", "y", "width", "height")])
        for box, (x, y, w, h) in zip(actual, settled, strict=True):
            assert all(abs(a-b) < 0.0001 for a, b in zip(box, (x, y+dy, w, h), strict=True))


def check_reference(ref, theme, scale, motion, mode, *, narrow=False, above=False):
    assert not (narrow and above)
    rtl = mode in (1, 2)
    direction = "rtl" if rtl else "ltr"
    assert (ref["version"], ref["theme"], ref["scale"], ref["motion"]) == ("9.75.0", theme, scale, motion)
    assert ref["viewport"] == {"width": 590 if above else 400 if narrow else 900, "height": 360}
    assert ref["dir"] == direction and ref["local"] == ("rtl" if mode in (1, 3) else "ltr")
    assert ref["setup"] == ["Tab"] + ["Enter"] * mode + ["Tab"]
    assert (ref["open"], ref["close"]) == (("ArrowLeft", "ArrowRight") if rtl else ("ArrowRight", "ArrowLeft"))
    times = [0, 1] if motion == "reduce" else [0, 50, 100, 200, 300, 400]
    states = ref["states"]
    assert [(s["stage"], s["ms"]) for s in states] == [(k, t) for k in ("open", "reopen") for t in times]
    for i, state in enumerate(states):
        assert state["focus"] == "Mail" and state["dir"] == direction
        assert len(state["timing"]) == 2
        for effect in state["timing"]:
            assert effect["duration"] == times[-1] and effect["delay"] == 0
            assert effect["easing"].replace(" ", "") == "cubic-bezier(0,0,0,1)"
        expected = ["Mail", SEND + SUBTITLE, SUBTITLE, "F4"] if above else ["Mail", "Link"]
        assert [row["label"] for row in state["labels"]] == expected
        if i >= len(times):
            first = states[i - len(times)]
            for field in ("box", "labels", "opacity", "hashes"):
                assert state[field] == first[field], field
            if above:
                assert state["runs"] == first["runs"]
    assert states[0]["opacity"] == 0 and states[-1]["opacity"] == 1
    if above:
        check_above(ref, times[-1])
        return
    assert states[0]["box"][1:] == states[-1]["box"][1:]
    opens_left = rtl != narrow
    x, y, width, _ = states[-1]["box"]
    # Historical wide captures predate the anchor field.
    if narrow or "anchor" in ref:
        ax, ay, aw, ah = ref["anchor"]
        assert ay == y and aw > 0 and ah > 0
        assert (x + width == ax) if opens_left else (x == ax + aw)
        if narrow:
            # The requested side cannot contain the panel. Its opposite can.
            assert (ax < width) if rtl else (ax + aw + width > ref["viewport"]["width"])
            assert 0 <= x and x + width <= ref["viewport"]["width"]
    assert x - states[0]["box"][0] == (-10 if opens_left else 10)


def collect(matrix, theme, scale, motion, mode, *, narrow=False, above=False):
    key = f"{theme}-{scale}-{motion}-{mode}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    check_reference(ref, theme, scale, motion, mode, narrow=narrow, above=above)
    actions = [{"key": k} for k in ref["setup"] + ["Enter"]]
    if narrow or above:
        actions.insert(0, {"setViewport": {**ref["viewport"], "scale": scale}})
    actions.extend([{"advanceMs": 500}, {"assertFocused": "Share"}])
    for s in ref["states"]:
        ms = s["ms"]
        if not ms:
            if s["stage"] == "reopen":
                actions.extend([{"key": ref["close"]}, {"advanceMs": 500}, {"assertFocused": "Share"}])
            actions.append({"key": ref["open"]})
        else:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        shot = f"{key}-{s['stage']}-{ms}.png"
        assert s["hashes"] == [digest(source.parent / shot)] * 5
        actions.extend([{"assertFocused": "Mail"}, {"tree": True}, {"screenshot": (matrix.root / shot).as_posix()}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, ref["states"], scale, actions


def child_boxes(nodes):
    def box(i):
        return [nodes[i]["bounds"][k] for k in ("x", "y", "width", "height")]

    idx, = [i for i, node in enumerate(nodes) if node["role"] == "Menu" and node["label"] == "Share"]
    rows = {node["label"]: i for i, node in enumerate(nodes) if i > idx and node["role"] == "MenuItem"}
    assert list(rows) == ["Mail", "Link"] and nodes[rows["Mail"]]["focused"]
    assert all(nodes[i + 2]["label"] == name for name, i in rows.items())
    return [box(idx - 1), *(box(i + 1) for i in rows.values())]


def above_boxes(nodes):
    focus, groups = native_boxes(nodes, child=True, bounds_key="bounds")
    assert focus == "Mail"
    caption = SEND + SUBTITLE
    labels = groups["labels"]
    return [groups["panels"]["Mail" + caption + "F4"], labels["Mail"], labels[caption],
            groups["subtitle"][SUBTITLE], labels["F4"]]


def compare(matrix, result, key, source, states, scale, actions, *,
            boxes=child_boxes, viewport=None, verify_return=None, lines=None):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and list(action) == [step["action"]] for step, action in zip(steps, actions, strict=True))
    width, height = viewport or (actions[0].get("setViewport", {}).get("width", 900), 360)
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    if verify_return is not None:
        verify_return(trees.pop(len(states) // 2))
    issues = matrix.report["issues"]
    frames = []
    for i, (s, tree) in enumerate(zip(states, trees, strict=True)):
        name = f"{key}-{s['stage']}-{s['ms']}.png"
        native, web = matrix.root / name, source.parent / name
        if s["stage"] == "reopen" and digest(native) != digest(matrix.root / f"{key}-open-{s['ms']}.png"):
            issues.append([key, i, "reopen"])
        with Image.open(web) as a, Image.open(native) as b:
            assert a.size == b.size == (width * scale, height * scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        x, y, w, h = s["box"]
        probes = [[round((x + w - 8) * scale) / scale, round((y + h - 9) * scale) / scale]]
        zones.append(dict(name="panel", box=s["box"], probes=probes))
        zones.extend(dict(name=row["label"], box=row["box"], probes=[]) for row in s["labels"])
        slot_count = len(zones)
        if lines:
            for line_name, line in lines(s):
                zones.append(dict(name=line_name, box=[line[k] for k in ("x", "y", "width", "height")], probes=[]))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for zone, box, row in zip(zones[:slot_count], boxes(tree), metrics[:slot_count], strict=True):
            target = edges(zone["box"], scale)
            actual = edges(box, scale)
            row.update(expected=target, actual=actual)
            if target != actual:
                issues.append([key, i, row["name"], "layout", target, actual])
        for row in metrics:
            if row["flagged"]:
                issues.append([key, i, row["name"], "pixels", row["over8"], row["flatPeak"]])
        frames.append(dict(ms=s["ms"], stage=s["stage"], regions=metrics,
                           viewport=check_viewport(diff, issues, key, i)))
    matrix.report["cases"][key] = dict(steps=len(steps), frames=frames)


def plan(matrix, *, narrow=False, above=False, resize=False):
    """Share PopupChild's host across resize and first-open recordings."""
    assert not resize or above
    profiles = [(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    settled = [direction.collect(matrix, theme, scale, mode, child=True, resize=True)
               for theme, scale in profiles for mode in range(4)] if resize else []
    moving = [collect(matrix, theme, scale, motion, mode, narrow=narrow, above=above)
              for theme, scale in profiles for motion in ("no-preference", "reduce") for mode in range(4)]
    return settled, moving


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--narrow", action="store_true")
    variant.add_argument("--above", action="store_true")
    variant.add_argument("--above-resize", action="store_true")
    options, args = parser.parse_known_args()
    above = options.above or options.above_resize
    prefix = "menu-popup-above" if above else "menu-popup-flip" if options.narrow else "menu-popup-motion"
    matrix = VisualMatrix("menus", args, prefix=prefix)
    settled, moving = plan(matrix, narrow=options.narrow, above=above, resize=options.above_resize)
    entry = "PopupChild" if above else "PopupDirection"
    results = matrix.run(source=f"examples/menus/src/{entry}.rv")
    for job in settled:
        direction.compare(matrix, results[job[0]], *job)
    for job in moving:
        compare(matrix, results[job[0]], *job, boxes=above_boxes if above else child_boxes,
                lines=above_lines if above else None)
    matrix.finish()
    print("Cases", len(results), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
