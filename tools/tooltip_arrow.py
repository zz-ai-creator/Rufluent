"""Check the arrow against its own Chrome crop inside each tooltip frame."""
from tooltip_direction import collect as collect_hints, compare as compare_hints
from visual_matrix import VisualMatrix

ENTRY = "examples/tooltips/src/Arrow.rv"
KEYS = ("rest", "Tab", "Tab", "Tab", "Tab", "Escape")
VIEWPORT = (520, 400)


def validate(state, i):
    assert state["action"] == KEYS[i]
    focus = (-1, 0, 1, 2, 3, 3)[i]
    assert state["focus"] == focus and len(state["buttons"]) == 4
    # CDP enumerates the nested RTL provider after the outer buttons.
    labels = ("Settings", "Reset", "Share", "Save")
    buttons = sorted((n for n in state["ax"] if n["role"] == "button"),
                     key=lambda n: labels.index(n["name"]))
    assert tuple(n["name"] for n in buttons) == labels
    state["ax"] = buttons + [n for n in state["ax"] if n["role"] != "button"]
    assert [n["focused"] for n in buttons] == [j == focus for j in range(4)]
    if KEYS[i] != "Tab":
        assert not state["tip"] and "arrow" not in state and len(state["ax"]) == 4
        return
    tip, = [n for n in state["ax"] if n["role"] == "tooltip"]
    assert tip["name"] == buttons[focus]["description"]
    assert state["dir"] == ("rtl" if focus == 2 else "ltr")
    x, y, w, h = state["tip"]
    bx, by, bw, bh = state["buttons"][focus]
    arrow = state["arrow"]
    assert arrow["placement"] == ("bottom", "top", "bottom-start", "right-start")[focus]
    ax, ay, aw, ah = arrow["box"]
    assert abs(aw - 12) < .1 and abs(ah - 12) < .1
    if focus == 3:
        assert x == bx + bw + 10 and y == by
        # The short panel clamps the arrow at the trailing corner.
        target = x + 1, min(by + bh/2, y + h - 1 - 8 - 4.242)
    else:
        above = focus == 1
        assert (by - y - h if above else y - by - bh) == 10
        if focus == 2:
            assert abs(x + w - bx - bw) <= .5
        target = bx + bw/2, y + h - 1 if above else y + 1
    assert max(abs(ax+aw/2-target[0]), abs(ay+ah/2-target[1])) <= .5


def collect(matrix, theme, scale):
    return collect_hints(matrix, theme, scale, keys=KEYS, verify=validate, viewport=VIEWPORT)


def compare(matrix, result, *job):
    compare_hints(matrix, result, *job, viewport=VIEWPORT)


def run():
    matrix = VisualMatrix("tooltips", prefix="tooltip-arrow")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ENTRY)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
