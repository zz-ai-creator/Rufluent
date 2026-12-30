"""Compare root menu motion and label positions at the top and bottom edges."""
import json

from menu_popup_motion import compare
from visual_matrix import VisualMatrix, digest

VIEWPORT = (560, 320)
SOURCE = "examples/menus/src/PopupEdges.rv"
CAPTIONS = ["مشاركة", "שינוי שם", "F2", "Delete"]


def check_reference(ref, theme, scale, motion, mode):
    assert (ref["version"], ref["theme"], ref["scale"], ref["motion"]) == ("9.75.0", theme, scale, motion)
    assert ref["viewport"] == {"width": VIEWPORT[0], "height": VIEWPORT[1]}
    rtl, above = mode % 2 == 1, mode >= 2
    assert (ref["dir"], ref["local"]) == (("rtl", "ltr") if rtl else ("ltr", "rtl"))
    assert ref["setup"] == ["Tab"] * (mode + 1) and (ref["open"], ref["close"]) == ("Enter", "Escape")
    times = [0, 1] if motion == "reduce" else [0, 50, 100, 200, 300, 400]
    states = ref["states"]
    assert [(s["stage"], s["ms"]) for s in states] == [(stage, t) for stage in ("open", "reopen") for t in times]
    ax, ay, aw, ah = ref["anchor"]
    x, y, w, h = states[-1]["box"]
    assert min(w, h, aw, ah) > 0
    assert (x + w == ax + aw) if rtl else (x == ax)
    assert (y + h == ay and ay + ah + h > VIEWPORT[1]) if above else (y == ay + ah)
    assert 0 <= y and y + h <= VIEWPORT[1]
    assert states[0]["box"] == [x, y + (10 if above else -10), w, h]
    assert states[0]["opacity"] == 0 and states[-1]["opacity"] == 1
    for i, state in enumerate(states):
        assert state["focus"] == CAPTIONS[0] and state["dir"] == ref["dir"]
        assert [r["label"] for r in state["labels"]] == CAPTIONS
        assert len(state["timing"]) == 2
        for effect in state["timing"]:
            assert effect["duration"] == times[-1] and effect["delay"] == 0
            assert effect["easing"].replace(" ", "") == "cubic-bezier(0,0,0,1)"
        if i >= len(times):
            for field in ("box", "labels", "opacity", "hashes"):
                assert state[field] == states[i - len(times)][field]


def root_boxes(nodes, *, bounds_key="bounds"):
    def box(i):
        return [nodes[i][bounds_key][k] for k in ("x", "y", "width", "height")]

    menu, = [i for i, n in enumerate(nodes) if n["role"] == "Menu" and n["label"] == "Actions"]
    # The keyboard ring can move the focused row to the end of paint order.
    # Identify each command independently and check its logical position.
    items = [i for i, n in enumerate(nodes) if n["role"] == "MenuItem"]
    assert len(items) == 3 and menu < min(items)
    rows = {nodes[i]["label"]: i for i in items}
    assert set(rows) == {CAPTIONS[0], " ".join(CAPTIONS[1:3]), CAPTIONS[3]}
    share, rename, delete = (rows[label] for label in (CAPTIONS[0], " ".join(CAPTIONS[1:3]), CAPTIONS[3]))
    assert [i for i in items if nodes[i]["focused"]] == [share]
    top, middle, bottom = (nodes[i]["layoutBounds"]["y"] for i in (share, rename, delete))
    assert top < middle < bottom
    assert [nodes[i]["label"] for i in (share + 2, rename + 2, rename + 3, delete + 2)] == CAPTIONS
    return [box(i) for i in (menu - 1, share + 1, rename + 1, rename + 3, delete + 1)]


def check_return(nodes, mode, anchor, *, count=4):
    # All triggers have the same accessible name.
    buttons = [n for n in nodes if n["role"] == "Button" and n["label"] == "Actions"]
    assert len(buttons) == count and not any(n["role"] == "Menu" for n in nodes)
    assert [i for i, n in enumerate(buttons) if n["focused"]] == [mode]
    assert [buttons[mode]["bounds"][k] for k in ("x", "y", "width", "height")] == anchor


def collect(matrix, theme, scale, motion, mode):
    key = f"{theme}-{scale}-{motion}-{mode}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    check_reference(ref, theme, scale, motion, mode)
    actions = [{"key": k} for k in ref["setup"]]
    for state in ref["states"]:
        ms = state["ms"]
        if ms == 0:
            if state["stage"] == "reopen":
                actions.extend([{"key": "Escape"}, {"advanceMs": 500}, {"tree": True}])
            actions.append({"key": "Enter"})
        else:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        shot = f"{key}-{state['stage']}-{ms}.png"
        assert state["hashes"] == [digest(source.parent / shot)] * 5
        actions.extend([{"assertFocused": CAPTIONS[0]}, {"tree": True}, {"screenshot": (matrix.root / shot).as_posix()}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, ref["states"], scale, actions, mode, ref["anchor"]


def score(matrix, results, jobs):
    for key, source, states, scale, actions, mode, anchor in jobs:
        compare(matrix, results[key], key, source, states, scale, actions, boxes=root_boxes, viewport=VIEWPORT,
                verify_return=lambda tree: check_return(tree, mode, anchor))
    matrix.finish()


def run():
    matrix = VisualMatrix("menus", prefix="menu-popup-edges")
    jobs = [collect(matrix, theme, scale, motion, mode)
            for theme in ("light", "dark") for scale in (1, 2)
            for motion in ("no-preference", "reduce") for mode in range(4)]
    score(matrix, matrix.run(source=SOURCE), jobs)
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
