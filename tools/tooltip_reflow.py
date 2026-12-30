"""Verify a visible keyboard hint while the anchor and viewport move."""
from PIL import Image, ImageChops
from tooltip_direction import collect, compare
from visual_matrix import VisualMatrix

ENTRY = "examples/tooltips/src/Reflow.rv"
VIEWPORT = (600, 400)
ACTIONS = ("rest", "Tab", {"scroll": 80}, {"scroll": 176}, {"scroll": 80}, {"scroll": 0},
           "Escape", "Tab", {"width": 800}, {"width": 600}, "Escape")


def validate(state, i):
    assert state["action"] == ACTIONS[i]
    focus = -1 if i == 0 else 0 if i <= 6 else 1
    offset = {2: 80, 3: 176, 4: 80}.get(i, 0)
    assert state["width"] == (800 if i == 8 else 600) and state["scroll"] == offset
    assert state["buttons"] == [[132, 200-offset, 96, 32], [480, 120, 96, 32]]
    assert state["focus"] == focus
    names = ("Share", "Save")
    buttons = sorted((n for n in state["ax"] if n["role"] == "button"), key=lambda n: names.index(n["name"]))
    assert tuple(n["name"] for n in buttons) == names
    assert [n["focused"] for n in buttons] == [j == focus for j in range(2)]
    tips = [n for n in state["ax"] if n["role"] == "tooltip"]
    state["ax"] = buttons + tips
    if i in (0, 6, 10):
        assert not tips and state["tip"] is None and "arrow" not in state
        return
    tip, = tips
    assert tip["name"] == buttons[focus]["description"] == ("مشاركة الملفات", "Save changes")[focus]
    assert state["dir"] == ("rtl", "ltr")[focus]
    x, y, w, h = state["tip"]
    bx, by, bw, bh = state["buttons"][focus]
    arrow = state["arrow"]
    ax, ay, aw, ah = arrow["box"]
    assert h == 28 and abs(aw-12) < .1 and abs(ah-12) < .1
    if focus == 0:
        assert arrow["placement"] == ("bottom" if i == 3 else "top")
        assert (y-by-bh if i == 3 else by-y-h) == 10
        target = bx+bw/2, y+1 if i == 3 else y+h-1
    else:
        assert arrow["placement"] == ("right-start" if i == 8 else "left-start")
        assert y == by and abs((x-bx-bw if i == 8 else bx-x-w)-10) <= .5
        target = x+1 if i == 8 else x+w-1, min(by+bh/2, y+h-1-8-4.242)
    assert max(abs(ax+aw/2-target[0]), abs(ay+ah/2-target[1])) <= .5


def arrow_center_error(nodes, arrow):
    # A dark arrow can point away from its trigger without exceeding the
    # pixel budget. Rotation about the center leaves this point unchanged.
    boxes = [n["layoutBounds"] for n in nodes if n["type"] == "div" and n["accessibilityHidden"]]
    tips = [b for b in boxes if abs(b["width"]-float(arrow["width"].removesuffix("px"))) <= 1
            and abs(b["height"]-float(arrow["height"].removesuffix("px"))) <= 1]
    if len(tips) != 1:
        return None
    box = tips[0]
    x, y, w, h = arrow["box"]
    return max(abs(box["x"]+box["width"]/2-(x+w/2)), abs(box["y"]+box["height"]/2-(y+h/2)))


def run():
    matrix = VisualMatrix("tooltips", prefix="tooltip-reflow")
    jobs = [collect(matrix, theme, scale, keys=ACTIONS, verify=validate, viewport=VIEWPORT)
            for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ENTRY)
    for job in jobs:
        key, source, states, _, scale = job
        compare(matrix, results[key], *job, viewport=VIEWPORT)
        trees = [s["elements"] for s in results[key]["steps"] if s["action"] == "tree"]
        for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
            if not state["tip"]:
                continue
            delta = arrow_center_error(nodes, state["arrow"])
            if delta is None or delta > 1:
                matrix.report["issues"].append([key, i, "arrow center", delta])
            file = f"{key}-{i}.png"
            x, y, w, h = state["tip"]
            with Image.open(source.parent/file) as a, Image.open(matrix.root/file) as b:
                for xx in (x+6, x+w-6):
                    p = round(xx*scale), round((y+h/2)*scale)
                    error = max(abs(m-n) for m, n in zip(a.getpixel(p)[:3], b.getpixel(p)[:3]))
                    if error > 1:
                        matrix.report["issues"].append([key, i, "flat fill", p, error])
        for first, last in ((1, 5), (2, 4), (7, 9)):
            for folder in (source.parent, matrix.root):
                with Image.open(folder/f"{key}-{first}.png") as a, Image.open(folder/f"{key}-{last}.png") as b:
                    change = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox()
                if change:
                    matrix.report["issues"].append([key, last, "return", first, str(folder), change])
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
