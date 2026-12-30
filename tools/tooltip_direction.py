"""Tooltips with formatted text and logical start placement in both directions."""
import json
from PIL import Image, ImageChops, ImageDraw

from visual_matrix import VisualMatrix, digest, region_from_crop
from context_regions import visible_crop

ENTRY = "examples/tooltips/src/Direction.rv"
KEYS = ("rest", *("Tab",)*8, "Escape", "Shift+Tab", "Tab", "Escape")
FOCUS = (-1, *range(8), 7, 6, 7, 7)


def validate(state, i):
    assert state["action"] == KEYS[i] and len(state["buttons"]) == 8
    assert state["focus"] == FOCUS[i]
    buttons = [v for v in state["ax"] if v["role"] == "button"]
    assert len(buttons) == 8
    assert [v["focused"] for v in buttons] == [j == FOCUS[i] for j in range(8)]
    shown = KEYS[i] not in ("rest", "Escape")
    assert bool(state["tip"]) == shown
    assert len(state["ax"]) == 8 + int(shown)
    assert len(state["parts"]) == (2 if i in (4, 8, 11) else 0)
    if not shown:
        assert state["dir"] is None
        return
    active = buttons[FOCUS[i]]
    tooltip, = [v for v in state["ax"] if v["role"] == "tooltip"]
    assert tooltip["name"] == (active["description"] or active["name"])
    assert state["dir"] == ("ltr" if FOCUS[i] < 4 else "rtl")
    x, _, width, height = state["tip"]
    assert height == 44
    if state["parts"]:
        assert " ".join(part["text"] for part in state["parts"]) == tooltip["name"]
        assert width < 240
    else:
        assert width == 240
    if FOCUS[i] % 4 == 1:
        left, _, size, _ = state["buttons"][FOCUS[i]]
        assert x == left if state["dir"] == "ltr" else x + width == left + size


def collect(matrix, theme, scale, *, keys=KEYS, verify=validate, viewport=(800, 520)):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": viewport[0], "height": viewport[1]}
    states = data["states"]
    actions = []
    for i, (state, press) in enumerate(zip(states, keys, strict=True)):
        verify(state, i)
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        if isinstance(press, dict) and "scroll" in press:
            actions.append({"wheel": {"at": [24, 160], "deltaY": press["scroll"] - states[i-1]["scroll"]}})
        elif isinstance(press, dict) and "width" in press:
            actions.append({"setViewport": {"width": press["width"], "height": viewport[1], "scale": scale}})
        elif i:
            actions.append({"key": press})
        # Allow the default delay on entry. Switching from an open hint
        # is immediate, as is Escape. Wait two frames for placement.
        delay = 250 if state["tip"] and not states[i-1]["tip"] else 0
        actions.extend([{"advanceMs": delay + 32}, {"tree": True},
                        {"screenshot": (matrix.root/file).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def compare(matrix, result, key, source, states, actions, scale, *, viewport=(800, 520)):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in action
               for step, action in zip(result["steps"], actions, strict=True))
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = matrix.report["cases"][key] = []
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        file = f"{key}-{i}.png"
        web = source.parent/file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (state.get("width", viewport[0])*scale, viewport[1]*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        mask = Image.new("L", diff.size, 255)
        frame = dict(viewport=sum(diff.histogram()[9:]), regions=[])
        frames.append(frame)
        manifest = matrix.regions(web, scale, source, f"/states/{i}")

        def check(name, box, node=None):
            x, y, w, h = box
            delta = None
            if node is not None:
                layout = node["bounds" if "scroll" in state and name.startswith("trigger-") else "layoutBounds"]
                dx, dy = layout["x"] - x, layout["y"] - y
                delta = max(abs(dx), abs(dy), abs(dx+layout["width"]-w), abs(dy+layout["height"]-h))
            stats = dict(name=name, delta=delta, flat=[])
            for pad, prefix in ((0, "inner_"), (4, "")):
                bounds = (x-pad, y-pad, x+w+pad, y+h+pad)
                rect = tuple(round(v*scale) for v in bounds)
                if pad == 0:
                    l, t, r, b = rect
                    ImageDraw.Draw(mask).rectangle((l, t, r-1, b-1), fill=0)
                crop = visible_crop(diff, rect)
                stats[prefix+"area"] = crop.width*crop.height
                stats[prefix+"over8"] = sum(crop.histogram()[9:])
            stats["peak"] = crop.getextrema()[1]
            manifest.append(region_from_crop(name, bounds, [], round_at_scale=scale))
            frame["regions"].append(stats)
            if ((delta is not None and delta > 1) or stats["over8"]*100 > stats["area"]
                    or stats["inner_over8"]*100 > stats["inner_area"]):
                issues.append([key, i, name, stats])

        buttons = sorted((n for n in nodes if n["role"] == "Button"), key=lambda n:n["template"])
        tips = [n for n in nodes if n["role"] == "Tooltip"]
        for j, (button, box) in enumerate(zip(buttons, state["buttons"], strict=True)):
            check(f"trigger-{j}", box, button)
        for role, group in (("button", buttons), ("tooltip", tips)):
            ax = [dict(role=role, name=n["label"], description=n["description"], focused=n["focused"])
                  for n in group]
            expected = [n for n in state["ax"] if n["role"] == role]
            if ax != expected:
                issues.append([key, i, role+"-accessibility", ax, expected])
        if state["tip"] and tips:
            tip, = tips
            check("tooltip", state["tip"], tip)
            if "arrow" in state:
                check("arrow", state["arrow"]["box"])
            for j, part in enumerate(state["parts"]):
                matches = [n for n in nodes if n["text"] == part["text"] and not n["accessibilityHidden"]]
                if len(matches) != 1:
                    issues.append([key, i, part["text"], len(matches)])
                else:
                    check(f"block-{j}", part["box"], matches[0])
        exterior = ImageChops.multiply(diff, mask)
        if frame["viewport"]*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", frame["viewport"]])
        frame["outside"] = sum(exterior.histogram()[9:])
        if frame["outside"]*100 > mask.histogram()[255]:
            issues.append([key, i, "exterior", frame["outside"]])


def run():
    matrix = VisualMatrix("tooltips", prefix="tooltip-dir")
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
