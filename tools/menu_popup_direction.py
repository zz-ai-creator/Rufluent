"""Measure real nested menu popups, including opposing trigger and provider directions."""
import argparse
import json
from PIL import Image, ImageChops
from menu_direction import heading_box, text_lines
from visual_matrix import VisualMatrix, digest, region_from_crop


TITLE = "إعادة تسمية ملف المشروع في مساحة العمل المشتركة (2026)"
SEND = "إرسال نسخة من ملف المشروع إلى فريق العمل المشترك (2026)"
SUBTITLE = "דוח שנתי (PDF 12)"
HEADING = "إعدادات المشاركة لجميع أعضاء المشروع وفريق الدعم (2026)"
GLYPHS = ("MenuButton__icon", "MenuButton__menuIcon", "MenuItem__icon", "MenuItem__submenuIndicator")


def wrapped_lines(state):
    """Check the measured text and line alignment before comparing its pixels."""
    if "focusRing" in state:
        text = ["Share", "Rename", "Delete"]
        if len(state["panels"]) == 2:
            text.extend(["Mail", SEND, SUBTITLE, "F4"])
        assert [r["text"] for r in state["runs"]] == text
        for run in state["runs"]:
            font = {SUBTITLE: [10, 400, 14], "F4": [12, 400, 20]}.get(run["text"], [14, 400, 20])
            assert run["font"] == font
        if len(state["panels"]) == 1:
            assert not state["subtitle"]
            return visual_lines(state, None, None)
        lines = check_caption(state, 1, 4, 5, SEND, "F4")
        if state.get("headers"):
            header, = state["headers"]
            run, = header["runs"]
            lines.extend((f"text/7/line-{i}", line) for i, line in enumerate(text_lines(run)))
        return lines
    details = "glyphs" in state
    index = 0 if details else 1
    text = [TITLE, SUBTITLE, "F2", "Rename", "Delete"] if details else ["Share", TITLE, SUBTITLE, "F2", "מחיקה"]
    if len(state["panels"]) == 2:
        text.extend(["Mail", "Link" if details else "קישור"])
    assert [run["text"] for run in state["runs"]] == text
    return check_caption(state, 0, index, index * 2, TITLE, "F2")


def check_caption(state, panel, index, slot, heading, key):
    assert state["panels"][panel]["box"][2] == 300
    assert state["items"][index]["box"][2:] == [290, 66]
    title, shortcut = state["labels"][slot:slot + 2]
    subtitle, = state["subtitle"]
    assert title["text"] == heading + SUBTITLE and subtitle["text"] == SUBTITLE
    x, y, w, h = title["box"]
    assert h == 54 and subtitle["box"] == [x + 2, y + 40, w - 4, 14]
    assert shortcut["text"] == key and shortcut["box"][1] + shortcut["box"][3] / 2 == y + h / 2
    return visual_lines(state, index, title)


def visual_lines(state, index, title):
    result = []
    if title:
        x, _, w, _ = title["box"]
    for n, run in enumerate(state["runs"]):
        lines = text_lines(run)
        assert len(lines) == (2 if n == index else 1)
        for i, line in enumerate(lines):
            if title and n in (index, index + 1):
                if title["dir"] == "rtl":
                    assert line["x"] + line["width"] == x + w - 2
                else:
                    assert line["x"] == x + 2
            result.append((f"text/{n}/line-{i}", line))
    return result


def check_trigger_details(state, provider, local):
    assert state["popup"] == "menu"
    assert state["expanded"] == ("true" if len(state["panels"]) == 2 else "false")
    assert state["items"][0]["text"] == TITLE + SUBTITLE + "F2"
    glyphs = state["glyphs"]
    assert tuple(g["text"] for g in glyphs) == GLYPHS
    assert [g["dir"] for g in glyphs] == [local, local, provider, provider]
    assert [g["box"][2:] for g in glyphs] == [[20, 20], [12, 12], [20, 20], [20, 20]]
    # The empty mark stays on the first line. The arrow centers on the full caption.
    mark = state["mark"]
    assert mark["visibility"] == "hidden" and mark["box"][2:] == [16, 16]
    y = state["labels"][0]["box"][1]
    assert mark["box"][1] == y + 2 and glyphs[2]["box"][1] == y
    assert glyphs[3]["box"][1] == y + 17


RESIZE_WIDTHS = (900, 900, 720, 720, 590, 720, 900, 900, 900)
RESIZE_RETURNS = ((0, 8), (1, 7), (3, 5))


def check_placement(state, provider, width, nested):
    assert state["width"] == width
    rtl = provider == "rtl"
    button = width/2 - 48
    assert state["trigger"][0]["box"] == [button, 72, 96, 32]
    left = button + 96 - 138 if rtl else button
    assert state["panels"][0]["box"] == [left, 104, 138, 110]
    assert state["items"][0]["box"] == [left+5, 109, 128, 32]
    if not nested:
        assert state["placements"] == ["bottom-start"]
        return
    # When neither side fits, Floating UI centers the panel above Share.
    if width == 590:
        side, x, y = "top", left + (138-300)/2, 109-110
    elif (width == 720) != rtl:
        side, x, y = "left-start", left+5-300, 109
    else:
        side, x, y = "right-start", left+138-5, 109
    assert state["placements"] == ["bottom-start", side]
    assert state["panels"][1]["box"] == [x, y, 300, 110]


def check_child(states, theme, *, resize=False, provider=None):
    names = {0: "Share", 3: "Mail", 4: SEND + SUBTITLE + "F4"}
    indices = (0, 3, 3, 4, 4, 4, 4, 3, 0) if resize else (0, 3, 4, 3, 0)
    for i, (state, index) in enumerate(zip(states, indices, strict=True)):
        assert state["focus"] == state["items"][index]["text"] == names[index]
        if resize:
            assert provider in ("rtl", "ltr")
            check_placement(state, provider, RESIZE_WIDTHS[i], index != 0)
        else:
            assert state["panels"][0] == states[0]["panels"][0]
            if index:
                assert state["panels"][1] == states[1]["panels"][1]
        ring = state["focusRing"]
        assert ring["box"] == state["items"][index]["box"] and ring["visible"]
        assert ring["width"] == "2px" and ring["edge"] == ["-2px"] * 4
        assert ring["color"] == ("rgb(0, 0, 0)" if theme == "light" else "rgb(255, 255, 255)")
    for a, b in (RESIZE_RETURNS if resize else ((1, 3),)):
        assert states[a]["hashes"] == states[b]["hashes"]


def header_block(header):
    rect = dict(zip(("x", "y", "width", "height"), header["box"], strict=True))
    block = heading_box(dict(header, box=rect), wrapped=True)
    return dict(text=header["text"], box=[block[k] for k in ("x", "y", "width", "height")])


def check_group(state, provider):
    if len(state["panels"]) == 1:
        assert not state["groups"] and not state.get("headers")
        return
    group, = state["groups"]
    mail, command = state["items"][3:]
    x, y, w, h = group["box"]
    title = ""
    if "headers" in state:
        header, = state["headers"]
        assert header["text"] == HEADING and header["dir"] == provider
        assert header["align"] == ("right" if provider == "rtl" else "left")
        assert header["box"] == [x, y, w, 32]
        assert header_block(header)["box"] == [x + 8, y - 4, w - 16, 40]
        assert state["panels"][1]["box"] == [x - 5, y - 5, 300, 140]
        title = HEADING
        y += 32
    assert group["dir"] == provider and group["text"] == title + mail["text"] + command["text"]
    assert [w, h] == [290, 130 if title else 98]
    assert mail["box"] == [x, y, w, 32]
    assert command["box"] == [x, y + 32, w, 66]


def collect(matrix, theme, scale, mode, *, wrapped=False, details=False, child=False, resize=False,
            grouped=False, heading=False):
    key = f"{theme}-{scale}-{mode}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["viewport"] == {"width": 900, "height": 360}
    provider, local = ("ltr", "rtl", "rtl", "ltr")[mode], ("ltr", "rtl", "ltr", "rtl")[mode]
    assert (ref["dir"], ref["local"]) == (provider, local)
    assert ref["setup"] == ["Tab"] + ["Enter"] * mode + ["Tab"]
    keys = ["ArrowRight", "ArrowLeft"] if provider == "ltr" else ["ArrowLeft", "ArrowRight"]
    states = ref["states"]
    if child:
        keys[1:1] = [720, "ArrowDown", 590, 720, 900, "ArrowUp"] if resize else ["ArrowDown", "ArrowUp"]
        check_child(states, theme, resize=resize, provider=provider)
    assert [s["key"] for s in states] == ["Enter"] + keys
    actions = [{"key": k} for k in ref["setup"]]
    for i, state in enumerate(states):
        trigger = TITLE + SUBTITLE + "F2" if details else "Share"
        nested = 0 < i < len(states) - 1
        if not child:
            assert state["focus"] == ("Mail" if nested else trigger)
        assert len(state["panels"]) == (2 if nested else 1)
        assert len(state["items"]) == (5 if nested else 3)
        assert len(state["labels"]) == (7 if nested else 4 if child else 5)
        assert len(state["trigger"]) == 1 and state["trigger"][0]["dir"] == local
        assert all(n["dir"] == provider for n in state["panels"] + state["items"] + state["labels"])
        assert ("glyphs" in state) == details
        if details:
            check_trigger_details(state, provider, local)
        assert ("focusRing" in state) == child
        assert ("groups" in state) == grouped
        assert ("headers" in state) == heading
        if grouped:
            check_group(state, provider)
        assert ("runs" in state) == ("subtitle" in state) == (wrapped or details or child)
        if wrapped or details or child:
            assert all(sub["dir"] == provider for sub in state["subtitle"])
            wrapped_lines(state)
        name = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        action = ({"setViewport": {"width": state["key"], "height": 360, "scale": scale}}
                  if type(state["key"]) is int else {"key": state["key"]})
        actions.extend([action, {"advanceMs": 500}, {"tree": True},
                        {"screenshot": (matrix.root / name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce" if resize else None)
    assert states[0]["hashes"] == states[-1]["hashes"]
    return key, source, states, scale, actions


def native_boxes(nodes, *, wrapped=False, details=False, child=False, grouped=False, heading=False,
                 bounds_key="layoutBounds"):
    def box(node):
        return [node[bounds_key][k] for k in ("x", "y", "width", "height")]

    focus = [node["label"] for node in nodes if node["focused"]]
    boxes = dict(trigger={}, panels={}, items={}, labels={})
    # The menu list follows its panel in the tree. Identify each list by
    # its labelled-by trigger, independent of which side the popup occupies.
    multiline = wrapped or details or child
    title = SEND if child else (TITLE if multiline else "Rename")
    shortcut = "F4" if child else "F2"
    caption = title + (SUBTITLE if multiline else "")
    accessible = title + (" " + SUBTITLE if multiline else "") + " " + shortcut
    trigger = accessible if details else "Share"
    if child:
        menus = {"Actions": "ShareRenameDelete", trigger: (HEADING if heading else "") + "Mail" + caption + shortcut}
        labels = {name: name for name in ("Share", "Rename", "Delete", "Mail")}
        labels[accessible] = title
    else:
        disabled, link = ("מחיקה", "קישור") if wrapped else ("Delete", "Link")
        plain = "Rename" if details else "Share"
        rows = caption + shortcut + plain if details else plain + caption + shortcut
        menus = {"Actions": rows + disabled, trigger: "Mail" + link}
        labels = {plain: plain, accessible: title, disabled: disabled, "Mail": "Mail", link: link}
    if multiline:
        boxes["subtitle"] = {}
    if details:
        boxes["glyphs"] = {}
    if grouped:
        boxes["groups"] = {}
    if heading:
        boxes.update(headers={}, headingBlocks={})
    for i, node in enumerate(nodes):
        name = node["label"]
        if node["role"] == "Button" and name == "Actions":
            boxes["trigger"][name] = box(node)
            if child:
                assert node["hasPopup"] is True and node["expanded"] is True
            if details:
                boxes["glyphs"][GLYPHS[0]] = box(nodes[i + 2])
                boxes["glyphs"][GLYPHS[1]] = box(nodes[i + 5])
        elif node["role"] == "Menu":
            assert menus[name] not in boxes["panels"]
            boxes["panels"][menus[name]] = box(nodes[i - 1])
        elif grouped and node["role"] == "Group":
            assert not boxes["groups"]
            boxes["groups"][menus[trigger]] = box(node)
            if heading:
                header, text = nodes[i + 1:i + 3]
                assert header["type"] == "div" and text["type"] == "text"
                assert name == text["label"] == HEADING
                boxes["headers"][name] = box(header)
                boxes["headingBlocks"][name] = box(text)
        elif node["role"] == "MenuItem":
            label = labels[name]
            content = caption if label == title else label
            start = i + 1
            if child and name == "Delete":
                assert node["disabled"] is True
            if (details or child) and name == trigger:
                assert node["hasPopup"] is True and node["expanded"] is any(n["role"] == "Menu" and n["label"] == trigger for n in nodes)
            if details and name == trigger:
                boxes["glyphs"][GLYPHS[2]] = box(nodes[i + 2])
                start += 2
            assert nodes[start + 1]["label"] == label and content not in boxes["labels"]
            boxes["items"][caption + shortcut if label == title else label] = box(node)
            boxes["labels"][content] = box(nodes[start])
            tail = start + 2
            if label == title:
                if multiline:
                    assert nodes[tail]["label"] == SUBTITLE
                    boxes["subtitle"][SUBTITLE] = box(nodes[tail])
                    tail += 1
                assert nodes[tail]["label"] == shortcut
                boxes["labels"][shortcut] = box(nodes[tail])
                tail += 1
            if name == trigger:
                boxes["labels"][""] = box(nodes[tail])
                if details:
                    boxes["glyphs"][GLYPHS[3]] = box(nodes[tail + 1])
    if (details or child) and focus == [accessible]:
        # AX joins the three visible strings with spaces. DOM textContent concatenates them.
        focus = [caption + shortcut]
    return (focus[0] if len(focus) == 1 else focus), boxes


def edges(box):
    x, y, w, h = box
    return x, y, x + w, y + h


def visible_crop(diff, bounds, scale):
    # A top fallback can put part of the panel and its margin offscreen.
    # Do not count synthetic black padding towards the allowed pixel budget.
    x, y, right, bottom = (round(v * scale) for v in bounds)
    rect = (max(0, x), max(0, y), min(diff.width, right), min(diff.height, bottom))
    assert rect[0] < rect[2] and rect[1] < rect[3]
    return diff.crop(rect)


def compare(matrix, result, key, source, states, scale, actions):
    issues = matrix.report["issues"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(step["ok"] and step["action"] in action for step, action in zip(steps, actions, strict=True))
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    frames = []
    matrix.report["cases"][key] = dict(steps=len(steps), frames=frames)
    panel_positions = {}
    child = "focusRing" in states[0]
    returns = ((0, 4), (1, 3)) if child else ((0, 2),)
    if child and "width" in states[0]:
        returns = RESIZE_RETURNS
    for a, b in returns:
        if digest(matrix.root / f"{key}-{a}.png") != digest(matrix.root / f"{key}-{b}.png"):
            issues.append([key, "restore", a, b] if child else [key, "restore"])
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        web = source.parent / f"{key}-{i}.png"
        with Image.open(web) as browser, Image.open(matrix.root / web.name) as native:
            width = state.get("width", 900)
            assert browser.size == native.size == (width * scale, 360 * scale)
            r, g, b = ImageChops.difference(browser.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport * 100 > diff.width * diff.height:
            issues.append([key, i, "viewport", viewport])
        regions = matrix.regions(web, scale, source, f"/states/{i}")
        details = "glyphs" in state
        focus, boxes = native_boxes(nodes, wrapped="runs" in state and not (details or child),
                                    details=details, child=child, grouped="groups" in state, heading="headers" in state)
        if child:
            for panel, bounds in boxes["panels"].items():
                previous = panel_positions.setdefault((panel, width), bounds)
                if previous != bounds:
                    issues.append([key, i, panel, "moved", previous, bounds])
        if focus != state["focus"]:
            issues.append([key, i, "focus", focus, state["focus"]])
        frame = dict(viewport=viewport, focus=focus, regions=[])
        frames.append(frame)
        for group in boxes:
            expected = [header_block(h) for h in state["headers"]] if group == "headingBlocks" else state[group]
            observed = boxes[group]
            if len(expected) != len(observed):
                issues.append([key, i, group, "count", len(observed), len(expected)])
            for row in expected:
                text = row["text"]
                name = f"{group}/{text or 'chevron'}"
                actual = observed.get(text)
                box = row["box"]
                delta = None if actual is None else max(abs(a - b) for a, b in zip(edges(box), edges(actual)))
                x, y, w, h = box
                probes = [] if group in ("labels", "subtitle", "glyphs") else [[x + w / 2, y + 2]]
                if group == "headingBlocks":
                    probes = []
                elif group == "headers":
                    probes = [[x + 4, y + h / 2], [x + w - 4, y + h / 2]]
                zone = dict(name=name, box=box, probes=probes)
                margin = []
                if child and group == "items" and text == state["focus"]:
                    for t in (1, 2):
                        margin.extend([[x-t, y+h/2], [x+w+t-1, y+h/2], [x+w/2, y-t], [x+w/2, y+h+t-1]])
                    zone["marginProbes"] = margin
                regions.append(zone)
                crop = visible_crop(diff, (x-4, y-4, x+w+4, y+h+4), scale)
                over = sum(crop.histogram()[9:])
                area = crop.width * crop.height
                flat = max((diff.getpixel((round(px*scale), round(py*scale))) for px, py in probes + margin), default=0)
                frame["regions"].append(dict(name=name, web=box, native=actual, delta=delta, flat=flat,
                                             area=area, over8=over, peak=crop.getextrema()[1]))
                if delta is None or delta > 1:
                    issues.append([key, i, name, "layout", delta])
                if flat > 1:
                    issues.append([key, i, name, "flat", flat])
                if over * 100 > area:
                    issues.append([key, i, name, "pixels", over, area])

        if "runs" in state:
            for name, line in wrapped_lines(state):
                x, y, w, h = (line[k] for k in ("x", "y", "width", "height"))
                crop_box = (x - 4, y - 4, x + w + 4, y + h + 4)
                regions.append(region_from_crop(name, crop_box, []))
                crop = visible_crop(diff, crop_box, scale)
                over, area = sum(crop.histogram()[9:]), crop.width * crop.height
                frame["regions"].append(dict(name=name, web=[x, y, w, h], over8=over,
                                             area=area, peak=crop.getextrema()[1]))
                if over * 100 > area:
                    issues.append([key, i, name, "pixels", over, area])


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--wrapped", action="store_true")
    mode.add_argument("--trigger-details", action="store_true")
    mode.add_argument("--child-wrap", action="store_true")
    mode.add_argument("--child-resize", action="store_true")
    mode.add_argument("--child-group", action="store_true")
    mode.add_argument("--child-heading", action="store_true")
    options, args = parser.parse_known_args()
    entry = "PopupWrapped" if options.wrapped else "PopupDirection"
    prefix = "menu-popup-wrapped" if options.wrapped else "menu-popup-direction"
    if options.trigger_details:
        entry, prefix = "PopupTriggerDetails", "menu-popup-trigger-details"
    if options.child_wrap:
        entry, prefix = "PopupChild", "menu-popup-child-wrap"
    if options.child_resize:
        entry, prefix = "PopupChild", "menu-popup-child-resize"
    if options.child_group:
        entry, prefix = "PopupGroup", "menu-popup-child-group"
    if options.child_heading:
        entry, prefix = "PopupHeading", "menu-popup-child-heading"
    grouped = options.child_group or options.child_heading
    child = options.child_wrap or options.child_resize or grouped
    matrix = VisualMatrix("menus", args, prefix=prefix)
    jobs = [collect(matrix, theme, scale, mode, wrapped=options.wrapped, details=options.trigger_details,
                    child=child, resize=options.child_resize, grouped=grouped, heading=options.child_heading)
            for theme in ("light", "dark") for scale in (1, 2) for mode in range(4)]
    results = matrix.run(source=f"examples/menus/src/{entry}.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
