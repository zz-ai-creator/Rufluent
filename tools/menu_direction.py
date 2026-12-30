"""Compare provider and local direction using four profiles in one native matrix."""
import argparse
import json
from PIL import Image, ImageChops
from context_regions import visible_crop
from visual_matrix import VisualMatrix, digest, region_from_crop


def pointer_target(previous, column, item, run):
    """Use the text range that was visible before the mouse moved."""
    box = previous["groups"][column][item]["runs"][run]["box"]
    assert box["width"] > 0 and box["height"] > 0
    return [int(box["x"] + box["width"] / 2), int(box["y"] + box["height"] / 2)]


def check_pointer(states):
    # Export title, subtitle and shortcut, Arabic link, disabled shortcut,
    # checkbox subtitle in the LTR column and switch title in the RTL column.
    targets = (None, None, (0, 9, 0), (0, 9, 1), (0, 9, 2), (0, 9, 2), (0, 9, 2),
               (0, 1, 0), (0, 1, 1), (0, 8, 1), (1, 3, 1), (2, 5, 0), None, None)
    for i, (state, target) in enumerate(zip(states, targets, strict=True)):
        if target:
            edge = {5: "pointerDown", 6: "pointerUp"}.get(i, "pointerMove")
            assert state["action"] == {edge: pointer_target(states[i - 1], *target)}
        elif i == 12:
            assert state["action"] == {"pointerMove": [8, 8]}
        else:
            assert state["action"] == ({"click": "Reverse"} if i else None)
        assert len(state["hit"]) == 3 and all(len(c) == 12 for c in state["hit"])
        for flag in ("hover", "active"):
            hits = [(j, k) for j, column in enumerate(state["hit"])
                    for k, row in enumerate(column) if row[flag]]
            assert hits == ([target[:2]] if target and (flag == "hover" or i == 5) else [])
    assert states[1]["groups"] == states[-2]["groups"]
    for before, after in ((0, 13), (1, 12), (4, 6)):
        assert states[before]["hashes"] == states[after]["hashes"]


def keyboard_actions(states, theme):
    keys = ["Tab"] + ["ArrowDown"] * 9 + ["End", "Home", "Tab", "ArrowDown", "Tab", "Shift+Tab", "Shift+Tab"]
    targets = [*range(10), 11, 0, 12, 13, 24, 13, 0]
    for state, key, target in zip(states, keys, targets, strict=True):
        assert state["direction"] == "rtl" and state["action"] == {"key": key}
        check_ring(state["focus"], target, theme)
    for a, z in ((0, 11), (0, 16), (13, 15)):
        assert states[a]["hashes"] == states[z]["hashes"]
    return [{"key": "Tab"}, {"key": "Enter"}]


def check_ring(ring, target, theme):
    assert ring["index"] == target and ring["visible"] and ring["width"] == "2px"
    assert ring["edge"] == ["-2px"] * 4
    assert ring["color"] == ("rgb(0, 0, 0)" if theme == "light" else "rgb(255, 255, 255)")


LOCALE_RETURNS = ((9, 11), (7, 12), (1, 13), (0, 14))


def check_locale_focus(states, theme):
    keys = ("Tab Tab", "ArrowDown", "Shift+Tab Enter Tab", "ArrowDown", "ArrowDown",
            "Shift+Tab Space Tab", "ArrowUp", "ArrowUp", "Tab", "ArrowDown", "Tab",
            "Shift+Tab", "Shift+Tab", "Shift+Tab Enter Tab", "Home")
    targets = (0, 1, 1, 2, 3, 3, 2, 1, 8, 9, 16, 9, 1, 1, 0)
    for i, (state, chord, target) in enumerate(zip(states, keys, targets, strict=True)):
        assert state["action"] == [{"key": k} for k in chord.split()]
        check_ring(state["focus"], target, theme)
        assert state["direction"] == ("rtl" if 2 <= i < 13 else "ltr")
        first = 0 if i < 2 else 2 if i < 5 else 5 if i < 13 else 13
        for rows, initial in zip(state["groups"], states[first]["groups"], strict=True):
            assert [(r["runs"], r["box"]) for r in rows] == [(r["runs"], r["box"]) for r in initial]
    check_languages([states[i] for i in (0, 2, 5, 13)])
    for before, after in LOCALE_RETURNS:
        assert states[before]["groups"] == states[after]["groups"]


def check_languages(states):
    assert [s["direction"] for s in states] == ["ltr", "rtl", "rtl", "ltr"]
    for language, state in zip((0, 1, 2, 0), states, strict=True):
        assert len(state["groups"]) == 3
        for rows in state["groups"]:
            assert len(rows) == 8
            assert rows[0]["runs"][0]["text"] == ("Open", "فتح مستند من مساحة العمل المشتركة", "פתיחה")[language]
            assert rows[5]["runs"][1]["text"] == ("Delete", "حذف", "מחיקה")[language]
            assert rows[3]["checked"] == "true" and rows[4]["href"] == "#guide"
            # Reflow the title and its chord independently of the provider direction.
            assert [len(text_lines(r)) for r in rows[3]["runs"]] == ([1, 1] if language == 1 else [2, 2])
            assert [len(text_lines(r)) for r in rows[1]["runs"]] == [2 if language == 2 else 1, 1, 1]
    for j in range(3):
        for k in range(8):
            assert len({s["groups"][j][k]["runs"][0]["text"] for s in states}) == 3


def check_translation(initial, current, rows, *, restored):
    """Catch remounts and stale names even when the rendered glyphs still match."""
    for before, node, row in zip(initial, current, rows, strict=True):
        assert (before["id"], before["elementId"]) == (node["id"], node["elementId"])
        assert node["label"] == " ".join(run["text"] for run in row["runs"])
        if restored:
            assert before["layoutBounds"] == node["layoutBounds"]


def collect(matrix, theme, scale, *, pointer=False, keyboard=False, localized=False):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0"
    if localized and keyboard:
        check_locale_focus(states, theme)
        actions = []
    elif keyboard:
        actions = keyboard_actions(states, theme)
    elif localized:
        check_languages(states)
        actions = []
    else:
        directions = ["ltr"] + ["rtl"] * (12 if pointer else 1) + ["ltr"]
        assert [s["direction"] for s in states] == directions
        if pointer:
            check_pointer(states)
        actions = []
    assert states[0]["groups"] == states[-1]["groups"]
    for i, state in enumerate(states):
        if localized and keyboard:
            actions.extend(state["action"])
            actions.append({"advanceMs": 300})
        elif keyboard or i:
            action = state["action"] if pointer or keyboard else {"click": "Language" if localized else "Reverse"}
            actions.extend([action, {"advanceMs": 300}])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, scale, actions


def edges(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    return x, y, x + w, y + h


# Offsets are relative to a control in the native preorder. The unchecked
# indicator keeps its box but omits the hidden SVG. Built-in chevrons use the
# same box for the slot and glyph. Custom indicators have their own inner box.
PARTS = (
    (2, 3), (1, 2, 4, 5), (1, 2, 4, 5), (1, 2, 4, 5), (1, 2), (1, 2), (2, 3),
    (1,), (1, 2, 3, 5, 6), (1, 3), (1, 3), (1, 3, 3), (1, 3, 3),
    (1, 2, 3), (1, None, 2), (1, 2, 3), (1, 3, 4, 5), (1, 3, 4), (1,), (2,),
)


# Content, optional subtext, then shortcut or submenu indicator and its SVG.
WRAPPED_PARTS = (
    (1, 3), (1, 3), (1, 3, 3), (1, 3, 4, 4),
    (1, 3, 4, 4), (1, 3), (1, 3, 4), (1, 3),
)


SHORTCUT_PARTS = (
    (1, 3), (1, 3), (1, 3, 4), (1, 3), (1, 3, 4), (1, 3), (1, 3, 4), (1, 3),
)
BIDI_SHORTCUT_PARTS = SHORTCUT_PARTS[:6]


SUBTITLE_PARTS = (
    (1, 3, 4), (1, 3, 4), (1, 3, 4, 4), (1, 3, 4), (1, 3, 4, 4), (1, 3, 4), (1, 3, 4),
)


BUTTON_LABEL_PARTS = ((2, 3), (1, 2, 4, 5), (1, 2, 4, 5), (1, 2, 4, 5), (2, 3), (2, 3), (2, 3))
EXPANDED_BUTTON_PARTS = tuple((2, 3) if k in (5, 7, 8) else (1, 2, 4, 5) for k in range(13))
BUTTON_VARIANTS = (BUTTON_LABEL_PARTS, EXPANDED_BUTTON_PARTS)


SELECTABLE_PARTS = (
    (1, 2, 3, 4, 5, 7, 8), (1, None, 2, 3, 5), (1, None, 2, 3, 4, 6), (1, 2, 3, 4, 6, 7),
    (1, 2, 3, 5, 6, 7, 8), (1, 2, 4, 5, 6), (1, 2, 4, 5, 6), (1, 2, 3, 5, 6, 7, 8),
)


BIDI_PARTS = WRAPPED_PARTS + ((1, 3), (1, 3), (1, 3, 4, 4), (1, 3, 3))


def text_lines(run):
    """Combine all fragments on each visual line, including reversed bidi runs."""
    fragments = run["fragments"]
    assert len(fragments) == run["lines"] and fragments
    lines = []
    for box in sorted(fragments, key=lambda b: b["y"] + b["height"] / 2):
        x, y, right, bottom = edges(box)
        assert right > x and bottom > y
        if lines and y < lines[-1][3] and bottom > lines[-1][1]:
            left, top, end, base = lines.pop()
            x, y = min(x, left), min(y, top)
            right, bottom = max(right, end), max(bottom, base)
        lines.append((x, y, right, bottom))
    union = tuple(fn(rect[i] for rect in lines) for i, fn in enumerate((min, min, max, max)))
    assert union == edges(run["box"])
    return [dict(x=x, y=y, width=r - x, height=b - y) for x, y, r, b in lines]


INDICATOR_PARTS = (
    (1, 3, 3), (1, 3, 3), (1, 2, 3, 5, 6, 6), (1, 2, 3, 5, 6, 7, 7),
    (1, 3, 3), (1, 3, 4, 4), (1, 3, 3), (1, 3, 3), (1, 3, 3), (1,),
)


# Each group has a heading and a command with a subtitle.
HEADING_PARTS = ((), (1, 3)) * 4


def heading_box(row, wrapped):
    """A short anonymous flex item hugs its text. A wrapped one fills the padded width."""
    run, = row["runs"]
    assert run["font"] == [12, 600, 20] and run["text"] == row["text"]
    lines = text_lines(run)
    assert len(lines) == (2 if wrapped else 1)
    outer = row["box"]
    assert outer["height"] == 32 and row["padding"] == ["8px", "8px"]
    # Local dir positions the flex item. Its text inherits provider alignment.
    right = row["align"] == "right" if wrapped else row["dir"] == "rtl"
    edge = 2 if right else 0
    for line in lines:
        assert edges(line)[edge] == edges(outer)[edge] + (-8 if right else 8)
    height = len(lines) * run["font"][2]
    return dict(x=outer["x"] + 8 if wrapped else run["box"]["x"],
                y=outer["y"] + (outer["height"] - height) / 2,
                width=outer["width"] - 16 if wrapped else run["box"]["width"], height=height)


# Two labelled groups with a presentation divider. Empty checkmark and
# icon slots participate in layout. Hidden check glyphs have no visible box.
SECTION_PARTS = (
    (), (1, 2, 3, 4, 6, 7), (1, 2, 3, 5), (1, 2, 3, 5, 5), (1, 2, 3, 5),
    (), (), (1, 2, 3, 4, 5, 7, 8), (1, None, 2, 3),
    (1, 2, 3, 4, 6), (1, None, 2, 3, 5), (1, 2, 4, 5, 6), (1, 2, 3, 5, 6),
)


def check_shortcut(row, direction):
    """Check both reference lines against the provider, including local dir overrides."""
    shortcut, = [part for part in row["parts"] if part["kind"].endswith("__secondaryContent")]
    rtl = direction == "rtl"
    assert shortcut["align"] == ("right" if rtl else "left")
    edge = 2 if rtl else 0
    inset = -2 if rtl else 2
    for line in text_lines(row["runs"][-1]):
        assert edges(line)[edge] == edges(shortcut["box"])[edge] + inset


def check_subtitle(row, direction, index):
    """Check each visual line and the center of the entire caption stack."""
    expected = ((1, 2, 1), (1, 3, 1), (1, 2), (1, 2, 2), (2, 2), (1, 2, 1), (1, 1, 1))[index]
    runs = row["runs"]
    lines = [text_lines(run) for run in runs]
    assert tuple(map(len, lines)) == expected
    assert [run["font"] for run in runs] == [[14, 400, 20], [10, 400, 14], [12, 400, 20]][:len(expected)]
    content, subtext, tail = row["parts"][:3]
    assert content["kind"].endswith("__content") and subtext["kind"].endswith("__subText")
    x, y, right, bottom = edges(content["box"])
    assert bottom - y == 20 * expected[0] + 14 * expected[1]
    assert edges(subtext["box"]) == (x + 2, y + 20 * expected[0], right - 2, bottom)
    assert row["box"]["height"] == bottom - y + 12
    for line in lines[0] + lines[1]:
        if direction == "rtl":
            assert edges(line)[2] == right - 2
        else:
            assert line["x"] == x + 2
    assert 2 * tail["box"]["y"] + tail["box"]["height"] == y + bottom
    if len(expected) == 3:
        check_shortcut(row, direction)
        assert tail["box"]["height"] == 20 * expected[2]
    else:
        assert tail["kind"].endswith("__submenuIndicator") and row["parts"][-1]["tag"] == "svg"


def check_expanded_button(button, node, index):
    assert button["expanded"] == ("false" if index == 9 else "true")
    assert button["disabled"] == (index in (8, 10, 12))
    assert button["ariaDisabled"] == ("true" if index in (6, 7, 11) else None)
    assert node["disabled"] == (button["disabled"] or button["ariaDisabled"] == "true")
    assert node["expanded"] == (button["expanded"] == "true")


def button_label_box(row, index, *, message_actions=False):
    """Find the text column between the two nonshrinking icon slots."""
    run, = row["runs"]
    lines = text_lines(run)
    assert row["align"] == "center"
    if message_actions:
        assert row["box"]["width"] == 214
        assert run["font"] == {2: [14, 600, 20], 3: [16, 600, 22]}.get(index, [12, 400, 16])
        assert len(lines) == (2, 2, 2, 3, 1, 1, 1)[index]
    else:
        assert row["box"]["width"] == 226
        assert run["font"] == {1: [12, 400, 16], 3: [16, 600, 22]}.get(index, [14, 600, 20])
        if row.get("button"):
            assert len(lines) == (2 if index in (0, 1, 2, 3, 9) else 1)
        else:
            assert len(lines) == (1 if index == 6 else 2)
    x, y, right, bottom = edges(row["box"])
    border = 1
    if row.get("button"):
        border = row["button"]["border"]
        assert border == (3 if index in (2, 3, 7, 8) else 1)
    left = x + border + float(row["padding"][0].removesuffix("px"))
    end = right - border - float(row["padding"][1].removesuffix("px"))
    for slot in row["parts"][::2]:
        assert slot["kind"].endswith(("__icon", "__menuIcon"))
        is_first = slot["kind"].endswith("__icon")
        width = slot["box"]["width"] + sum(float(m.removesuffix("px")) for m in slot["margin"])
        if is_first == (row["dir"] == "ltr"):
            left += width
        else:
            end -= width
    for line in lines:
        assert abs(line["x"] + line["width"] / 2 - (left + end) / 2) <= 1 / 64
    height = run["font"][2] * len(lines)
    if len(lines) == 1:
        left, _, end, _ = edges(lines[0])
    return dict(x=left, y=(y + bottom - height) / 2, width=end - left, height=height)


def check_switch(row, direction, *, custom):
    """Only Fluent's default circle moves with the checked state."""
    track, glyph = row["parts"][-2:]
    assert track["kind"].endswith("__switchIndicator")
    assert glyph["tag"] == "svg" and row["checked"] in ("true", "false")
    box, thumb = track["box"], glyph["box"]
    assert (box["width"], box["height"]) == (40, 20)
    assert thumb["width"] == thumb["height"] == 18
    right = (direction == "rtl") ^ (not custom and row["checked"] == "true")
    assert thumb["x"] - box["x"] == (21 if right else 1)
    assert thumb["y"] - box["y"] == 1


def section_positions(nodes, controls):
    assert len(controls) == 31
    ordered = [controls[0]]
    for start in range(1, 31, 10):
        rows = controls[start:start + 10]
        first, second = rows[0] - 2, rows[4] - 2
        divider = second - 2
        assert nodes[first - 1]["role"] == nodes[second - 1]["role"] == "Group"
        assert rows[3] < divider < second
        ordered.extend([first, *rows[:4], divider, second, *rows[4:]])
    return ordered


# Pairs alternate between a primary action and its neighbour. An icon-only
# trigger has no caption, and only the second action draws a divider.
SPLIT_PARTS = (
    (1, 2, 3), (2, 4, 4), (1, 2, 3, 4, 6), (2, 4, 4),
    (1, 2, 3), (2, 2), (1, 2, 3, 4, 6, 7), (2, 2),
    (1, 2, 3, 5), (2, 3, 4), (1, 2, 3), (2, 3, 4),
    (1, 3), (2, 4, 4), (1, 3), (2, 4, 4),
)


# With a link next to a command each is first of its type. Only the second
# of two matching elements has a leading divider and a compact layout.
SPLIT_LINK_PARTS = (
    (1, 3), (2,), (1, 2, 3), (2,),
    (1,), (1,), (1,), (1, 3),
    (1,), (1, 3, 4), (1,), (1, 3, 3),
    (1, 3), (2, 4, 5), (1,), (2, 4, 4),
)

# In a split action the final ordinary item supplies the multiline flag.
# A submenu trigger does not update it, even when the trigger has a subtitle.
SPLIT_CAPTION_PARTS = (
    (1,), (2, 4), (1, 3), (2, 4),
    (1,), (2, 4), (1,), (2, 4, 5, 5),
    (1, 3), (2, 4, 5, 6), (1, 3), (2, 4, 5),
    (1,), (1, 3), (1, 3), (2, 4),
)

SPLIT_VARIANTS = (SPLIT_LINK_PARTS, SPLIT_CAPTION_PARTS)


# Closed submenu buttons, either direct or inside the anchor of a nested
# menu. The last two buttons are outside the pairs and keep both columns.
TRIGGER_PARTS = (
    (1, 2, 3), (2, 4, 5), (1, 2, 3, 5), (2, 4, 5),
    (1, 2, 3), (2, 4, 5), (1, 2, 3, 5, 6), (2, 4, 5),
    (1, 2, 3, 5, 6), (1, 2, 3, 5, 6),
)


# The checkmark in row 6 reserves space even though the glyph is hidden.
SUBMENU_LABEL_PARTS = (
    (1, 3, 4), (1, 3, 4, 5), (1, 2, 3, 5, 6, 7), (1, 2, 3, 5, 6, 7, 8),
    (1, 3, 4, 5), (1, 3, 4, 5), (None, None, 1, 3, 4, 5), (1, 2, 3, 5, 6, 7, 8),
)


def check_submenu_label(node, row, k):
    assert row["trigger"] == dict(popup="menu", expanded="false", disabled="true" if k == 5 else None)
    assert node["hasPopup"] is True and node["expanded"] is False
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [1], [1, 1], [1, 1], [1, 1, 1], [2, 1], [1, 1], [1, 1], [1, 1, 1],
    )[k]
    assert "Unused" not in row["text"]
    slots = [p["kind"].split("__")[-1] for p in row["parts"]]
    assert ("icon" in slots) == (k in (2, 3, 7))
    assert ("checkmark" in slots) == (k == 6)
    assert ("subText" in slots) == (k in (1, 3, 4, 5, 7))
    assert ("secondaryContent" in slots) == (k in (2, 3, 6, 7))
    assert slots[-2] == "submenuIndicator" and row["parts"][-1]["tag"] == "svg"
    for dimension in ("width", "height"):
        assert row["parts"][-1]["box"][dimension] == (12 if k in (5, 7) else 20)


def trigger_offsets(nodes, start, k, row):
    trigger = k >= 8 or k % 2 == 1
    assert row["trigger"] == dict(popup="menu" if trigger else None,
                                  expanded="false" if trigger else None,
                                  disabled="true" if k == 3 else None)
    assert nodes[start]["hasPopup"] is trigger
    assert nodes[start]["expanded"] is (False if trigger else None)
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [1], [1], [1, 1], [1], [2], [1], [1, 1, 1], [1], [1], [2],
    )[k]
    if k < 8:
        assert row["split"]["multiline"] == (k in (2, 3, 6, 7))
        assert row["box"]["height"] == (32, 32, 46, 32, 52, 52, 46, 32)[k]
    slots = [part["kind"].split("__")[-1] for part in row["parts"]]
    assert ("checkmark" in slots) == ("icon" in slots) == (not trigger or k >= 8)
    assert ("submenuIndicator" in slots) == trigger
    offsets = TRIGGER_PARTS[k]
    if trigger:
        arrow = 1
        while nodes[start + arrow]["type"] == "span":
            arrow += 1
        assert nodes[start + arrow]["type"] == "div" and nodes[start + arrow]["role"] is None
        if k < 8:
            # Old triggers had two empty columns and nested ones lacked a divider.
            assert arrow in (5, 6, 7)
            offsets = (arrow - 3, arrow - 1, arrow)
        else:
            assert arrow == offsets[-1]
    title = offsets[slots.index("content")]
    for n, run in enumerate(row["runs"]):
        assert nodes[start + title + 1 + n]["label"] == run["text"]
    return offsets


# Hidden checkmarks have no entry in the native tree. Check their space
# through the next slot and their paint through a separate crop.
MARK_PARTS = (
    (None, None, 1, 3), (None, None, 1, 3), (1, 2, 3, 4, 5, 7, 8),
    (None, None, 1, 2, 3), (1, 2, 3, 5), (None, None, 1, 3),
    (1, 2, 3), (1, 2, 3), (1, 2, 3), (None, None, 1, 2, 3),
    (None, None, 1, 3), (None, None, 1, 2, 3, 5),
)


CONTENT_PARTS = (
    (1, 3), (1, 3), (1, 3, 4, 4), (1, 2, 3, 5, 6),
    (1, 2, 3, 5), (1, 3, 4, 5), (1, 2, 3), (1, 2, 3),
    (1, 3), (1, 3, 4), (1, 3, 4), (1, 3),
)

LOCALIZED_PARTS = (
    (1, 3), (1, 3, 4), (1, 3, 4, 4), (1, 2, 3, 5),
    (1, 3), (1, 3), (1, 3, 3), (1,),
)


def check_mark(row, k, direction):
    """The column follows local direction. Its inline glyph follows text alignment."""
    slots = row["parts"]
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [1, 1], [1, 1], [1, 1, 1], [1], [1, 1], [1, 1], [1], [1], [1], [1], [1, 1], [2, 1],
    )[k]
    assert any(p["kind"].endswith("__content") for p in slots) == (k not in (8, 9))
    if k == 8:
        assert "visibility" not in row and slots[0]["kind"].endswith("__icon")
        return
    slot, glyph, following = slots[:3]
    assert slot["kind"].endswith("__checkmark") and glyph["tag"] == "svg"
    visible = k in (2, 4, 6, 7)
    assert row["visibility"] == ("visible" if visible else "hidden")
    assert (row["checked"] == "true") == visible
    x, y, right, _ = edges(row["box"])
    col = right - 22 if row["dir"] == "rtl" else x + 6
    assert slot["box"] == dict(x=col, y=y + 8, width=16, height=16)
    start, _, end, _ = edges(following["box"])
    assert (col - end if row["dir"] == "rtl" else start - col - 16) == 4
    size = 12 if k in (0, 2, 3, 6, 9, 10) else 16
    left = col + (16 - size if direction == "rtl" else 0)
    assert glyph["box"] == dict(x=left, y=y + (11 if size == 12 else 8), width=size, height=size)


def split_divider(row):
    """Fluent paints a 1px ::before at the start of the local flex row."""
    assert row["split"]["divider"] == "1px"
    left, y, right, _ = edges(row["box"])
    start = left + float(row["padding"][0][:-2])
    if row["dir"] == "rtl":
        start = right - float(row["padding"][1][:-2]) - 1
    return dict(x=start, y=y + 6, width=1, height=20)


def check_split_link(row, k):
    link = k in (0, 1, 2, 3, 5, 6, 8, 10)
    assert row["tag"] == ("a" if link else "div")
    assert (row["href"] is not None) == link
    split = row["split"]
    assert split["divider"] == ("1px" if k in (1, 3, 13, 15) else "auto")
    assert split["multiline"] == (k in (12, 13))
    assert (split["alignSelf"] == "center") == (k == 13)
    if 4 <= k < 12:
        assert row["box"]["width"] * 2 == split["group"]["width"]
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [1, 1], [1], [2], [1], [1], [1], [1], [1, 1],
        [1], [1], [1], [1], [1, 1], [1], [2], [1],
    )[k]


def check_split_caption(row, k):
    split = row["split"]
    group = split["group"]
    centered = k in (1, 3, 5, 9, 11)
    assert split["multiline"] == (k // 2 in (0, 1, 2, 4, 5, 6))
    assert (split["alignSelf"] == "center") == centered
    assert split["divider"] == ("1px" if k % 2 and k != 13 else "auto")
    assert row["href"] == ("#guide" if k == 12 else None)
    height = (32 if k == 11 else 46) if centered else group["height"]
    assert row["box"]["height"] == height
    assert row["box"]["y"] == group["y"] + (group["height"] - height) / 2
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [2], [1, 1], [2, 1], [1, 1], [1], [1, 1], [2], [1, 1],
        [2, 1], [1, 1], [1, 1], [1], [2], [1, 1], [1, 1], [1, 1],
    )[k]


def check_split(row, k):
    split = row["split"]
    centered = k // 2 in (1, 3, 6)
    assert split["multiline"] == centered
    assert (split["alignSelf"] == "center") == (centered and k % 2 == 1)
    outer = split["group"]
    assert row["box"]["height"] == (32 if centered and k % 2 else outer["height"])
    assert row["box"]["y"] == outer["y"] + (outer["height"] - row["box"]["height"]) / 2
    assert [len(text_lines(run)) for run in row["runs"]] == (
        [1], [1], [1, 1], [1], [2], [], [1, 1, 1], [],
        [1, 1], [1], [1], [1], [1, 1], [1], [1, 1], [1],
    )[k]
    reserved = k < 12 and (not k % 2 or k in (9, 11))
    slots = [part["kind"].split("__")[-1] for part in row["parts"]]
    assert ("checkmark" in slots) == ("icon" in slots) == reserved
    assert ("submenuIndicator" in slots) == (k in (1, 3, 5, 7, 13, 15))
    if k in (5, 7):
        assert row["label"] and row["box"]["width"] == 31


def split_offsets(nodes, start, k, row):
    check_split(row, k)
    offsets = SPLIT_PARTS[k]
    if k in (1, 3, 5, 7, 13, 15):
        # Legacy captures include two extra reserved spans before the title.
        # Keep the control and divider comparisons and locate the real arrow.
        arrow = 2
        while nodes[start + arrow]["type"] == "span":
            arrow += 1
        assert nodes[start + arrow]["type"] == "div" and nodes[start + arrow]["role"] is None
        extra = arrow - offsets[-1]
        assert extra == 0 or (extra == 2 and k < 8)
        offsets = tuple(i + extra for i in offsets)
    if row["runs"]:
        title = next(i for i, p in enumerate(row["parts"]) if p["kind"].endswith("__content"))
        for n, run in enumerate(row["runs"]):
            assert nodes[start + offsets[title] + 1 + n]["label"] == run["text"]
    return offsets


def measure(nodes, start, k, row, parts, *, message_actions=False):
    if parts is HEADING_PARTS:
        if k % 2 == 0:
            group, header, text = nodes[start - 1:start + 2]
            assert group["role"] == "Group" and header["type"] == "div" and text["type"] == "text"
            assert row["kind"] == "fui-MenuGroupHeader" and group["label"] == text["label"] == row["text"]
            line = heading_box(row, k in (2, 4))
            boxes = [("header", row["box"], header["layoutBounds"]), ("lines", line, text["layoutBounds"])]
            return [(part, max(abs(a - b) for a, b in zip(edges(web), edges(native))))
                    for part, web, native in boxes]
        assert [nodes[start + n]["label"] for n in (2, 3)] == [run["text"] for run in row["runs"]]
    if parts is SECTION_PARTS:
        node = nodes[start]
        assert len(row["runs"]) == (1, 3, 2, 1, 2, 0, 1, 3, 1, 2, 2, 2, 1)[k]
        if k in (0, 5, 6):
            assert node["type"] == "div"
            outer = row["box"]
            boxes = [(row["kind"], outer, node["layoutBounds"])]
            if k == 5:
                assert row["kind"] == "fui-MenuDivider" and node["accessibilityHidden"]
            else:
                group, text = nodes[start - 1], nodes[start + 1]
                assert row["kind"] == "fui-MenuGroupHeader" and text["type"] == "text"
                assert group["label"] == text["label"] == row["text"]
                run, = row["runs"]
                assert run["lines"] == 1 and run["font"] == [12, 600, 20]
                # The DOM Range has font bounds. The anonymous flex item is
                # a centered line box, with the same horizontal text edges.
                height = run["font"][2]
                line = dict(run["box"], y=outer["y"] + (outer["height"] - height) / 2, height=height)
                boxes.append(("header-line", line, text["layoutBounds"]))
            return [(part, max(abs(a - b) for a, b in zip(edges(web), edges(native))))
                    for part, web, native in boxes]
        slots = {p["kind"].split("__")[-1]: p["box"] for p in row["parts"]}
        assert slots["icon"]["width"] == 20
        if k in (11, 12):
            assert "checkmark" not in slots and slots["switchIndicator"]["width"] == 40
        else:
            assert slots["checkmark"]["width"] == 16

    if parts is SELECTABLE_PARTS:
        runs = row["runs"]
        expected = ((1, 1, 1), (2, 2), (1, 1), (2, 1, 2), (2, 1, 2), (2, 2), (1, 1), (1, 1, 1))
        assert tuple(len(text_lines(run)) for run in runs) == expected[k]
        assert row["checked"] == ("true" if k in (0, 3, 4, 7) else "false")
        assert row["role"] == ("menuitemradio" if k in (2, 3) else "menuitemcheckbox")
        caption = next(i for i, part in enumerate(row["parts"]) if part["kind"].endswith("__content"))
        for n, run in enumerate(runs):
            assert nodes[start + parts[k][caption] + 1 + n]["label"] == run["text"]
    if parts in (BIDI_PARTS, SHORTCUT_PARTS, BIDI_SHORTCUT_PARTS, SUBTITLE_PARTS):
        runs = row["runs"]
        # Check individual labels before comparing the combined accessible name.
        for index, run in enumerate(runs):
            assert nodes[start + 2 + index]["label"] == run["text"]
    if parts is SHORTCUT_PARTS or parts is BIDI_SHORTCUT_PARTS:
        expected = ((1, 1), (2, 2), (2, 1, 2), (1, 1), (1, 1, 1), (2, 2), (1, 1, 1), (1, 1))
        if parts is BIDI_SHORTCUT_PARTS:
            expected = ((1, 1), (2, 2), (2, 1, 2), (2, 2), (1, 1, 1), (2, 2))
        assert tuple(len(text_lines(run)) for run in runs) == expected[k]
        assert row["parts"][-1]["kind"].endswith("__secondaryContent")
        assert runs[-1]["font"] == [12, 400, 20]
    if parts is BIDI_PARTS:
        assert len(runs) == (2, 2, 1, 2, 2, 2, 3, 2, 2, 2, 2, 1)[k]
        assert len(text_lines(runs[0])) == (2 if k in (2, 4, 5) else 1)
        assert all(len(text_lines(run)) == 1 for run in runs[1:])
        assert any(p["kind"].endswith("__subText") for p in row["parts"]) == (k in (3, 4, 6, 10))
    if parts is WRAPPED_PARTS:
        # A wrapped headline and a separate subtext slot have different alignment rules.
        assert row["runs"][0]["lines"] == (2 if k in (0, 1, 2, 4, 5) else 1)
        assert any(p["kind"].endswith("__subText") for p in row["parts"]) == (k in (3, 4, 6))
    if parts is INDICATOR_PARTS:
        assert row["runs"][0]["lines"] == (2 if k in (1, 3, 7) else 1)
        assert any(p["kind"].endswith("__subText") for p in row["parts"]) == (k in (2, 3, 5))
        if k != 9:
            slot, icon = row["parts"][-2:]
            assert slot["kind"].endswith("__submenuIndicator") and icon["tag"] == "svg"
            for dimension in ("width", "height"):
                assert slot["box"][dimension] == 20
                assert icon["box"][dimension] == (12 if k in (0, 2, 4, 5, 8) else 20)
    node = nodes[start]
    assert node["role"].lower() == (row["role"] or "button")
    assert node["label"].replace(" ", "") == (row["label"] or row["text"]).replace(" ", "")
    disabled_index = 10 if parts is PARTS else 5
    if parts is SECTION_PARTS:
        disabled_index = 4
    if parts is SPLIT_PARTS:
        disabled_index = 13
    if parts is TRIGGER_PARTS:
        disabled_index = 3
    if parts is MARK_PARTS:
        disabled_index = 6
    if parts is CONTENT_PARTS:
        disabled_index = 8
        slots = [p["kind"].split("__")[-1] for p in row["parts"]]
        assert ("content" in slots) == (k not in (6, 7))
        assert ("subText" in slots) == (k in (2, 3, 5, 9, 10))
        assert "Unused" not in row["text"]
    if parts is EXPANDED_BUTTON_PARTS:
        check_expanded_button(row["button"], node, k)
    else:
        assert node["disabled"] == (k == disabled_index)
    assert node.get("href") == row["href"]
    assert node.get("checked") is {None: None, "true": True, "false": False}[row["checked"]]
    pairs = [("control", row["box"], node["layoutBounds"])]
    offsets = parts[k]
    if parts is SUBMENU_LABEL_PARTS:
        check_submenu_label(node, row, k)
    if parts in SPLIT_VARIANTS:
        if parts is SPLIT_LINK_PARTS:
            check_split_link(row, k)
        else:
            check_split_caption(row, k)
        assert (node["type"] == "a") == (row["tag"] == "a")
    if parts in (MARK_PARTS, CONTENT_PARTS, LOCALIZED_PARTS, SUBMENU_LABEL_PARTS, *SPLIT_VARIANTS):
        labels = []
        for part, n in zip(row["parts"], offsets, strict=True):
            if part["kind"].endswith("__content"):
                labels.append(nodes[start + n + 1]["label"])
            elif part["kind"].endswith(("__subText", "__secondaryContent")):
                labels.append(nodes[start + n]["label"])
        assert labels == [run["text"] for run in row["runs"]]
    if parts is TRIGGER_PARTS:
        offsets = trigger_offsets(nodes, start, k, row)
    elif parts is SPLIT_PARTS:
        offsets = split_offsets(nodes, start, k, row)
    if parts in (SPLIT_PARTS, *SPLIT_VARIANTS) or (parts is TRIGGER_PARTS and k < 8):
        if k % 2:
            if parts not in SPLIT_VARIANTS or row["split"]["divider"] == "1px":
                pairs.append(("divider", split_divider(row), nodes[start + 1]["layoutBounds"]))
        else:
            assert nodes[start - 1]["role"] == "Group"
            pairs.append(("group", row["split"]["group"], nodes[start - 1]["layoutBounds"]))
    for index, (part, offset) in enumerate(zip(row["parts"], offsets, strict=True)):
        if offset is None:
            continue
        # Built-in chevrons and older captures draw the SVG directly.
        # A custom indicator can have a smaller glyph inside a separate slot.
        if (part["tag"] == "svg" and index and row["parts"][index - 1]["kind"].endswith("__submenuIndicator")
                and nodes[start + offset]["type"] == "span"):
            offset += 1
            assert nodes[start + offset]["type"] == "div"
        # The switch thumb translates after layout.
        switch = (parts is PARTS and k in (16, 17)) or (parts is SECTION_PARTS and k in (11, 12))
        switch = switch or (parts is SELECTABLE_PARTS and k >= 4)
        switch = switch or (parts is CONTENT_PARTS and k == 5)
        thumb = switch and offset == parts[k][-1]
        actual = nodes[start + offset]["bounds" if thumb else "layoutBounds"]
        pairs.append((f"{index}-{part['kind']}", part["box"], actual))
    if parts is PARTS and k < 7 and row["text"]:
        label = nodes[start + (1 if k in (0, 6) else 3)]["layoutBounds"]
        text, = row["runs"]
        pairs.append(("caption", text["box"], label))
    if parts in BUTTON_VARIANTS:
        label = nodes[start + offsets[-2] - 1]
        assert label["label"] == row["runs"][0]["text"]
        if message_actions:
            pairs.append(("actions", row["actions"]["box"], nodes[start - 1]["layoutBounds"]))
        pairs.append(("caption", button_label_box(row, k, message_actions=message_actions), label["layoutBounds"]))
    return [(name, max(abs(a - b) for a, b in zip(edges(w), edges(n)))) for name, w, n in pairs]


LINE_PARTS = (
    LOCALIZED_PARTS,
    HEADING_PARTS, BIDI_PARTS, SHORTCUT_PARTS, BIDI_SHORTCUT_PARTS, SUBTITLE_PARTS, *BUTTON_VARIANTS,
    SELECTABLE_PARTS, SPLIT_PARTS, *SPLIT_VARIANTS, TRIGGER_PARTS, MARK_PARTS, CONTENT_PARTS, SUBMENU_LABEL_PARTS,
)


def compare(matrix, result, key, source, states, scale, actions, *, parts, keyboard=False, message_actions=False):
    width, height = (988, 854) if parts is PARTS else (766, 660)
    if parts in (HEADING_PARTS, SECTION_PARTS, SELECTABLE_PARTS, SPLIT_PARTS, *SPLIT_VARIANTS, TRIGGER_PARTS,
                 MARK_PARTS, CONTENT_PARTS, LOCALIZED_PARTS, SUBMENU_LABEL_PARTS):
        width, height = 868, 660
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    assert len(trees) == len(states)
    for i, state in enumerate(states):
        path = source.parent / f"{key}-{i}.png"
        assert state["hashes"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (width*scale, height*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        case.setdefault("viewport", []).append(viewport)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        assert len(state["groups"]) == 3
        frame = []
        nodes = trees[i]
        controls = [n for n, el in enumerate(nodes)
                    if el["role"] in ("Button", "MenuItem", "MenuItemCheckbox", "MenuItemRadio")]
        if parts is SECTION_PARTS:
            controls = section_positions(nodes, controls)
        elif parts is HEADING_PARTS:
            controls = [controls[0]] + [i for n in controls[1:] for i in (n - 2, n)]
        localized = parts is LOCALIZED_PARTS
        assert len(controls) == 1 + 3 * len(parts)
        assert nodes[controls[0]]["label"] == ("Language" if localized else "Reverse")
        if localized:
            # A focused row can paint after its siblings. Within each list,
            # identify visual order before checking stable IDs and labels.
            if keyboard:
                for start in range(1, len(controls), len(parts)):
                    rows = controls[start:start + len(parts)]
                    controls[start:start + len(parts)] = sorted(rows, key=lambda n: nodes[n]["layoutBounds"]["y"])
            current = [nodes[n] for n in controls[1:]]
            if not i:
                initial = current
                case["itemIds"] = [node["id"] for node in initial]
                assert len(set(case["itemIds"])) == 24
            check_translation(initial, current, [r for group in state["groups"] for r in group],
                              restored=i == len(states) - 1)
        if keyboard:
            focus = [index for index, node in enumerate(nodes) if node["focused"]]
            expected = controls[1 + state["focus"]["index"]]
            if focus != [expected]:
                issues.append([key, i, "focus", expected, focus])
        for j, rows in enumerate(state["groups"]):
            assert len(rows) == len(parts)
            for k, row in enumerate(rows):
                assert row["dir"] == (state["direction"], "ltr", "rtl")[j]
                if parts is HEADING_PARTS and k % 2 == 0:
                    assert row["align"] == ("right" if state["direction"] == "rtl" else "left")
                if message_actions:
                    # Fluent flips the action padding with the provider even in a local dir override.
                    left = 12 if state["direction"] == "rtl" else 0
                    container = row["actions"]
                    assert container["box"]["width"] == 226 and container["dir"] == row["dir"]
                    assert container["padding"] == [f"{left}px", f"{12-left}px"]
                    assert row["box"]["x"] == container["box"]["x"] + left
                bounds = measure(nodes, controls[1 + len(parts) * j + k], k, row, parts,
                                 message_actions=message_actions)
                name = f"{j}-{k}-{row['label'] or row['text']}"
                regions = [(name, row["box"], bounds)]
                if parts is SECTION_PARTS:
                    # A shorter run or a reversed chevron can fit inside the row budget.
                    regions.extend((f"{name}/text-{n}", run["box"], [])
                                   for n, run in enumerate(row["runs"]))
                    if k == 3:
                        assert row["parts"][-1]["tag"] == "svg"
                        regions.append((name + "/chevron", row["parts"][-1]["box"], []))
                if parts is SELECTABLE_PARTS:
                    if k >= 4:
                        check_switch(row, state["direction"], custom=k >= 6)
                        regions.append((name + "/switch", row["parts"][-2]["box"], []))
                        regions.append((name + "/thumb", row["parts"][-1]["box"], []))
                    else:
                        assert row["parts"][0]["kind"].endswith("__checkmark")
                        regions.append((name + "/check", row["parts"][0]["box"], []))
                if parts in (CONTENT_PARTS, LOCALIZED_PARTS):
                    if parts is CONTENT_PARTS and k == 5:
                        check_switch(row, state["direction"], custom=False)
                        regions.append((name + "/switch", row["parts"][-2]["box"], []))
                    for part in row["parts"]:
                        if part["tag"] == "svg":
                            regions.append((name + "/glyph", part["box"], []))
                if parts is MARK_PARTS:
                    check_mark(row, k, state["direction"])
                    if k != 8:
                        regions.append((name + "/mark", row["parts"][0]["box"], []))
                    if row["parts"][-1]["kind"].endswith("__secondaryContent"):
                        check_shortcut(row, state["direction"])
                if parts in SPLIT_VARIANTS and row["split"]["divider"] == "1px":
                    regions.append((name + "/divider", split_divider(row), []))
                if parts in (SUBMENU_LABEL_PARTS, *SPLIT_VARIANTS):
                    for n, part in enumerate(row["parts"]):
                        if part["tag"] == "svg":
                            regions.append((f"{name}/icon-{n}", part["box"], []))
                if parts is TRIGGER_PARTS:
                    if k in (1, 3, 5, 7):
                        regions.append((name + "/divider", split_divider(row), []))
                    if k in (1, 3, 5, 7, 8, 9):
                        regions.append((name + "/chevron", row["parts"][-1]["box"], []))
                    if k == 6:
                        check_shortcut(row, state["direction"])
                if parts is SPLIT_PARTS:
                    if k % 2:
                        regions.append((name + "/divider", split_divider(row), []))
                    if k in (1, 3, 5, 7, 13, 15):
                        regions.append((name + "/chevron", row["parts"][-1]["box"], []))
                    if k in (6, 14):
                        check_shortcut(row, state["direction"])
                if parts in (SHORTCUT_PARTS, BIDI_SHORTCUT_PARTS, SELECTABLE_PARTS):
                    check_shortcut(row, state["direction"])
                if parts is SUBTITLE_PARTS:
                    check_subtitle(row, state["direction"], k)
                if parts in BUTTON_VARIANTS:
                    for part in row["parts"][::2]:
                        regions.append((name + "/" + part["kind"].split("__")[-1], part["box"], []))
                if parts in LINE_PARTS:
                    for n, run in enumerate(row["runs"]):
                        for line, box in enumerate(text_lines(run)):
                            regions.append((f"{name}/text-{n}-line-{line}", box, []))
                    if (parts is BIDI_PARTS and k in (2, 3, 4, 10, 11)) or (parts is SUBTITLE_PARTS and k in (2, 4)):
                        assert row["parts"][-1]["tag"] == "svg"
                        regions.append((name + "/chevron", row["parts"][-1]["box"], []))
                if parts is INDICATOR_PARTS and k != 9:
                    # A missing or reversed small icon may pass the whole-row budget.
                    regions.append((name + "/indicator", row["parts"][-2]["box"], []))
                for region, rect, checks in regions:
                    x, y, right, bottom = edges(rect)
                    box = [x - 4, y - 4, right + 4, bottom + 4]
                    crop = visible_crop(diff, tuple(round(v * scale) for v in box))
                    count, area = sum(crop.histogram()[9:]), crop.width * crop.height
                    divider = parts is SECTION_PARTS and k == 5
                    probes = [[(x + right) / 2, y if divider else y + 2]]
                    if parts is EXPANDED_BUTTON_PARTS:
                        probes = [[(x + right) / 2, y + dy] for dy in (0, 2, 3)]
                    if parts is HEADING_PARTS and k % 2 == 0:
                        probes = [[x + 2, y + 2], [right - 2, y + 2]]
                    if region != name and (parts is SECTION_PARTS or parts in LINE_PARTS):
                        probes = []  # The enclosing row already checks the background.
                    margin = []
                    if keyboard and region == name and state["focus"]["index"] == j * len(parts) + k:
                        # Sample both CSS pixels of the outside ring on each straight edge.
                        for offset in (1, 2):
                            margin.extend([[x - offset, (y + bottom) / 2],
                                           [right + offset - 1, (y + bottom) / 2],
                                           [(x + right) / 2, y - offset],
                                           [(x + right) / 2, bottom + offset - 1]])
                    flat = max((diff.getpixel(tuple(round(v * scale) for v in point))
                                for point in probes + margin), default=0)
                    zone = region_from_crop(region, box, probes, round_at_scale=scale)
                    if margin:
                        zone["marginProbes"] = [[round(v * scale) / scale for v in pt] for pt in margin]
                    zones.append(zone)
                    frame.append(dict(name=region, over8=count, area=area, peak=crop.getextrema()[1],
                                      edges=checks, flat=flat))
                    for reason, failed in (("layout", any(d > 1 for _, d in checks)),
                                           ("flat", flat > 1), ("pixels", count * 100 > area)):
                        if failed:
                            if region != name:
                                reason = region.rsplit("/", 1)[1] + "-" + reason
                            issues.append([key, i, j, k, reason, count, area])
        case["frames"].append(frame)
    restores = [(0, len(states) - 1, "restore")]
    if parts is CONTENT_PARTS and len(states) == 14:
        restores.extend([(1, 12, "leave"), (4, 6, "release")])
    if keyboard and parts is LOCALIZED_PARTS:
        restores.extend((a, b, f"return-{b}") for a, b in LOCALE_RETURNS[:-1])
        # Record damage from repainting the same browser state separately.
        # The comparison above uses the actual five stable frames for each visit.
        case["referenceReturns"] = []
        for a, b in LOCALE_RETURNS:
            with Image.open(source.parent / f"{key}-{a}.png") as start, Image.open(source.parent / f"{key}-{b}.png") as end:
                r, g, blue = ImageChops.difference(start.convert("RGB"), end.convert("RGB")).split()
                delta = ImageChops.lighter(ImageChops.lighter(r, g), blue)
            case["referenceReturns"].append(dict(before=a, after=b, box=delta.getbbox(),
                                                 peak=delta.getextrema()[1], changed=sum(delta.histogram()[1:])))
    elif keyboard:
        restores.extend([(0, 11, "home"), (13, 15, "backtab")])
    for before, after, reason in restores:
        if digest(matrix.root / f"{key}-{before}.png") != digest(matrix.root / f"{key}-{after}.png"):
            issues.append([key, reason])


def run():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--wrapping", action="store_true")
    mode.add_argument("--indicators", action="store_true")
    mode.add_argument("--headings", action="store_true")
    mode.add_argument("--sections", action="store_true")
    mode.add_argument("--bidi", action="store_true")
    mode.add_argument("--shortcuts", action="store_true")
    mode.add_argument("--bidi-shortcuts", action="store_true")
    mode.add_argument("--subtitles", action="store_true")
    mode.add_argument("--button-labels", action="store_true")
    mode.add_argument("--expanded-buttons", action="store_true")
    mode.add_argument("--message-actions", action="store_true")
    mode.add_argument("--selectable", action="store_true")
    mode.add_argument("--split", action="store_true")
    mode.add_argument("--split-links", action="store_true")
    mode.add_argument("--split-captions", action="store_true")
    mode.add_argument("--triggers", action="store_true")
    mode.add_argument("--submenu-labels", action="store_true")
    mode.add_argument("--marks", action="store_true")
    mode.add_argument("--content", action="store_true")
    mode.add_argument("--localized", action="store_true")
    mode.add_argument("--localized-focus", action="store_true")
    mode.add_argument("--pointer", action="store_true")
    mode.add_argument("--keyboard", action="store_true")
    options, args = parser.parse_known_args()
    localized = options.localized or options.localized_focus
    keyboard = options.keyboard or options.localized_focus
    if localized:
        entry, parts = "Localized", LOCALIZED_PARTS
    elif options.content or options.pointer or options.keyboard:
        entry, parts = "Content", CONTENT_PARTS
    elif options.marks:
        entry, parts = "Marks", MARK_PARTS
    elif options.submenu_labels:
        entry, parts = "SubmenuLabels", SUBMENU_LABEL_PARTS
    elif options.triggers:
        entry, parts = "TriggerPairs", TRIGGER_PARTS
    elif options.split_links:
        entry, parts = "SplitLinks", SPLIT_LINK_PARTS
    elif options.split_captions:
        entry, parts = "SplitCaptions", SPLIT_CAPTION_PARTS
    elif options.split:
        entry, parts = "SplitActions", SPLIT_PARTS
    elif options.selectable:
        entry, parts = "Selectable", SELECTABLE_PARTS
    elif options.shortcuts:
        entry, parts = "Shortcuts", SHORTCUT_PARTS
    elif options.bidi_shortcuts:
        entry, parts = "BidiShortcuts", BIDI_SHORTCUT_PARTS
    elif options.subtitles:
        entry, parts = "Subtitles", SUBTITLE_PARTS
    elif options.message_actions:
        entry, parts = "MessageActions", BUTTON_LABEL_PARTS
    elif options.expanded_buttons:
        entry, parts = "ExpandedButtons", EXPANDED_BUTTON_PARTS
    elif options.button_labels:
        entry, parts = "ButtonLabels", BUTTON_LABEL_PARTS
    elif options.bidi:
        entry, parts = "Bidi", BIDI_PARTS
    elif options.headings:
        entry, parts = "Headings", HEADING_PARTS
    elif options.sections:
        entry, parts = "Sections", SECTION_PARTS
    elif options.indicators:
        entry, parts = "Indicators", INDICATOR_PARTS
    elif options.wrapping:
        entry, parts = "Wrapping", WRAPPED_PARTS
    else:
        entry, parts = "Direction", PARTS
    prefix = "menu-" + ("keyboard" if options.keyboard else "pointer" if options.pointer else entry.lower())
    if options.localized_focus:
        prefix = "menu-localized-focus"
    matrix = VisualMatrix("menus", args, prefix=prefix)
    jobs = [collect(matrix, theme, scale, pointer=options.pointer, keyboard=keyboard, localized=localized)
            for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=f"examples/menus/src/{entry}.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job, parts=parts, keyboard=keyboard,
                message_actions=options.message_actions)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
