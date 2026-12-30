"""Check line reconstruction for mixed-direction menu text without a browser."""
import unittest

from PIL import Image

from menu_availability import parts as availability_parts
from menu_child_flow import compare as compare_flow, crop as flow_crop
from menu_direction import (
    button_label_box, check_expanded_button, check_mark, check_pointer, check_shortcut, check_split, check_split_caption,
    check_split_link, check_subtitle,
    check_locale_focus, check_submenu_label, check_switch, check_translation, heading_box,
    keyboard_actions, split_divider, text_lines, trigger_offsets,
)
from menu_popup_direction import (
    GLYPHS, HEADING, SEND, SUBTITLE, TITLE, check_child, check_group, check_placement, check_trigger_details,
    native_boxes, visible_crop, wrapped_lines,
)
from menu_popup_edges import CAPTIONS, root_boxes
from menu_focus_ring import measure as measure_ring
from menu_text_edges import measure as measure_text
from split_direction import caption_box


def rect(x, y, width, height=19):
    return dict(x=x, y=y, width=width, height=height)


def run(box, *fragments):
    return dict(box=box, lines=len(fragments), fragments=list(fragments))


class MenuLanguageTests(unittest.TestCase):
    def test_text_edges_exclude_the_margin_and_compare_all_three_channels(self):
        browser = Image.new("RGB", (20, 20), (120, 120, 120))
        native = browser.copy()
        for x, pixel in ((2, (116, 118, 120)), (3, (117, 118, 120)), (4, (80, 80, 255))):
            browser.putpixel((x, 2), pixel)
        # The right edge at two CSS pixels excludes the brightly colored pixel at x=4.
        self.assertEqual(measure_text(browser, native, rect(1, 1, 1, 1), 2),
                         dict(web=1, native=0, peak=4))

    def test_fractional_focus_outline_preserves_each_side_and_threshold(self):
        state = dict(box=[96, 52.905506, 138, 110],
                     labels=[dict(box=[107, 63.905506, 116, 19.999996])])
        web = Image.new("RGB", (560, 320))
        native = web.copy()
        for x, y, value in ((102, 55, 8), (227, 55, 9), (104, 91, 45), (225, 91, 9),
                            (228, 55, 255), (103, 91, 255)):
            native.putpixel((x, y), (0, 0, value))
        result = measure_ring(web, native, state)
        self.assertEqual(result["upper"], dict(box=(102, 55, 228, 56), peak=9, over8=1))
        self.assertEqual(result["lower"], dict(box=(104, 91, 226, 92), peak=45, over8=2))

    def test_reentry_checks_the_remembered_row_across_rtl_languages(self):
        def label(text, wrapped=False):
            first, second = rect(0, 0, 80), rect(0, 20, 45)
            boxes = run(rect(0, 0, 80, 39), first, second) if wrapped else run(first, first)
            return dict(boxes, text=text)

        def column(index):
            rows = [dict(box=rect(0, y * 50, 260), runs=[label(f"{index}-{y}")]) for y in range(8)]
            rows[0]["runs"] = [label(("Open", "فتح مستند من مساحة العمل المشتركة", "פתיחה")[index])]
            rows[1]["runs"] = [label(f"export-{index}", index == 2), label("Hint"), label("Ctrl+Shift+E")]
            rows[3].update(checked="true", runs=[label(f"comments-{index}", index != 1),
                                                label("Ctrl+K Ctrl+C", index != 1)])
            rows[4]["href"] = "#guide"
            rows[5]["runs"].append(label(("Delete", "حذف", "מחיקה")[index]))
            return [rows] * 3

        commands = [
            (0, 0, "Tab Tab"), (0, 1, "ArrowDown"),
            (1, 1, "Shift+Tab Enter Tab"), (1, 2, "ArrowDown"), (1, 3, "ArrowDown"),
            (2, 3, "Shift+Tab Space Tab"), (2, 2, "ArrowUp"), (2, 1, "ArrowUp"),
            (2, 8, "Tab"), (2, 9, "ArrowDown"), (2, 16, "Tab"), (2, 9, "Shift+Tab"),
            (2, 1, "Shift+Tab"), (0, 1, "Shift+Tab Enter Tab"), (0, 0, "Home"),
        ]
        states = [dict(groups=column(index), direction="rtl" if index else "ltr",
                       action=[dict(key=k) for k in keys.split()],
                       focus=dict(index=row, visible=True, width="2px", edge=["-2px"] * 4, color="rgb(0, 0, 0)"))
                  for index, row, keys in commands]
        check_locale_focus(states, "light")
        entry = states[5]
        for wrong in (dict(groups=column(1)), dict(focus=dict(entry["focus"], index=0)),
                      dict(action=entry["action"][1:]), dict(direction="ltr")):
            with self.assertRaises(AssertionError):
                check_locale_focus([*states[:5], dict(entry, **wrong), *states[6:]], "light")

    def test_language_change_preserves_identity_and_restores_wrapping(self):
        initial = dict(id=7, elementId="export", label="Export Ctrl+E", layoutBounds=rect(0, 0, 260, 32))
        translated = dict(initial, label="ייצוא Ctrl+E", layoutBounds=rect(0, 0, 260, 52))
        hebrew = dict(runs=[dict(text="ייצוא"), dict(text="Ctrl+E")])
        check_translation([initial], [translated], [hebrew], restored=False)
        for change in (dict(id=8), dict(elementId="other"), dict(label=initial["label"]), dict(label="ייצואCtrl+E")):
            with self.assertRaises(AssertionError):
                check_translation([initial], [dict(translated, **change)], [hebrew], restored=False)
        english = dict(runs=[dict(text="Export"), dict(text="Ctrl+E")])
        with self.assertRaises(AssertionError):
            check_translation([initial], [dict(translated, label=initial["label"])], [english], restored=True)


class MenuButtonLabels(unittest.TestCase):
    def test_rtl_activation_uses_both_icon_margins_after_wrapping(self):
        row = dict(box=rect(240, 124, 200, 52), dir="rtl", font=["14px", "600", "20px"],
                   icons=[dict(rect(407, 140, 20, 20), left=407), dict(rect(253, 145, 12, 12), right=265)],
                   text=rect(273, 130, 124, 39),
                   fragments=[rect(336, 150, 15), rect(273, 130, 124), rect(319, 150, 17)])
        parts = {name: (box, offset) for name, box, offset, _ in availability_parts(row, True)}
        self.assertEqual(parts["caption"], (rect(269, 130, 132, 40), 3))
        self.assertEqual(parts["line-0"], (rect(273, 130, 124), None))
        self.assertEqual(parts["line-1"], (rect(319, 150, 32), None))
        row["fragments"].pop()
        row["fragments"][0]["width"] = 163
        with self.assertRaises(AssertionError):
            list(availability_parts(row, True))

    def test_expanded_rtl_outline_keeps_text_and_arrow_separate_on_focus(self):
        row = dict(box=rect(240, 104, 200, 36), text=rect(311.25, 112, 47.5),
                   icons=[rect(364.75, 112, 20, 20), rect(295.25, 117, 12, 12)],
                   font=["14px", "600", "20px"])
        for height in (36, 32):
            row["box"]["height"] = height
            parts = {name: (box, offset) for name, box, offset, _ in availability_parts(row)}
            self.assertEqual(parts["caption"], (rect(311.25, 94 + height / 2, 47.5, 20), 3))
            self.assertEqual(parts["chevron"], (row["icons"][1], 5))
        row["font"][1] = "400"
        with self.assertRaises(AssertionError):
            list(availability_parts(row))

    def test_action_size_defaults_to_small_but_allows_medium(self):
        row = dict(self.reference(), box=rect(0, 0, 214, 40), padding=["8px", "8px"])
        # In RTL the trailing slot occupies 16px on the left.
        small = dict(run(rect(65, 4, 100, 31), rect(65, 4, 100, 15), rect(75, 20, 80, 15)),
                     font=[12, 400, 16])
        row["runs"] = [small]
        self.assertEqual(button_label_box(row, 0, message_actions=True), rect(25, 4, 180, 32))
        with self.assertRaises(AssertionError):
            button_label_box(row, 2, message_actions=True)
        row.update(box=rect(0, 0, 214, 52), padding=["12px", "12px"])
        row["parts"][:0] = [dict(kind="fui-MenuButton__icon", box=rect(181, 16, 20, 20),
                               margin=["6px", "0px"]), dict(tag="svg")]
        row["runs"] = [dict(run(rect(52, 6, 100, 39), rect(52, 6, 100), rect(62, 26, 80)),
                            font=[14, 600, 20])]
        self.assertEqual(button_label_box(row, 2, message_actions=True), rect(29, 6, 146, 40))
        with self.assertRaises(AssertionError):
            button_label_box(row, 1, message_actions=True)

    def test_short_vertical_toolbar_label_keeps_intrinsic_width(self):
        line = rect(30, 26, 36)
        caption = dict(
            run(line, line), padding=[12, 12], align="center", axis="column", after=False,
            icon=dict(box=rect(38, 6, 20, 20), margin=[0, 0]),
        )
        button = dict(dir="ltr", box=rect(0, 0, 96, 52), caption=caption, font=["14px", "600", "20px"])
        self.assertEqual(caption_box(button, 8, toolbar=True)[0], rect(30, 26, 36, 20))
        with self.assertRaises(AssertionError):
            caption_box(button, 3, toolbar=True)

    def test_vertical_toolbar_caption_uses_slot_height_and_preserves_order_in_rtl(self):
        for after in (True, False):
            with self.subTest(after=after):
                top = 6 if after else 26
                slot = rect(90, 46 if after else 6, 20, 20)
                caption = dict(
                    run(rect(50, top, 100, 39), rect(50, top, 100), rect(60, top + 20, 80)),
                    padding=[12, 12], align="center", axis="column", after=after,
                    icon=dict(box=slot, margin=[0, 0]),
                )
                button = dict(dir="rtl", box=rect(0, 0, 200, 72), caption=caption, font=["14px", "600", "20px"])
                index = 7 if after else 1
                self.assertEqual(caption_box(button, index, toolbar=True)[0], rect(13, top, 174, 40))
                for invalid in (dict(after=not after), dict(axis="row"),
                                dict(icon=dict(box=dict(slot, height=24), margin=[0, 0])),
                                dict(icon=dict(box=dict(slot, y=26), margin=[0, 0]))):
                    with self.assertRaises(AssertionError):
                        caption_box(dict(button, caption=dict(caption, **invalid)), index, toolbar=True)

    def test_split_trailing_icon_reserves_space_on_the_left_in_rtl(self):
        caption = dict(
            run(rect(63, 6, 100, 39), rect(63, 6, 100), rect(73, 26, 80)),
            padding=[12, 12], align="center", icon=dict(box=rect(19, 16, 20, 20), margin=[6, 0]),
        )
        button = dict(dir="rtl", box=rect(0, 0, 200, 52), caption=caption, font=["14px", "600", "20px"])
        box, lines = caption_box(button, 4)
        self.assertEqual(box, rect(39, 6, 148, 40))
        self.assertEqual(len(lines), 2)
        button["dir"] = "ltr"
        with self.assertRaises(AssertionError):
            caption_box(button, 4)
        self.assertEqual(caption_box(button, 2)[0], box)

    def reference(self):
        return dict(
            box=rect(0, 0, 226, 52), align="center", dir="rtl", padding=["12px", "12px"],
            parts=[
                dict(kind="fui-MenuButton__menuIcon", box=rect(17, 20, 12, 12), margin=["4px", "0px"]),
                dict(tag="svg"),
            ],
            runs=[dict(run(rect(71, 6, 100, 39), rect(71, 6, 100), rect(81, 26, 80)),
                       font=[14, 600, 20])],
        )

    def test_each_line_centers_on_space_after_the_arrow_margin(self):
        row = self.reference()
        self.assertEqual(button_label_box(row, 0), rect(29, 6, 184, 40))
        row["runs"][0]["fragments"][1]["x"] += 1
        with self.assertRaises(AssertionError):
            button_label_box(row, 0)

    def test_expanded_outline_reserves_three_pixels_on_both_sides(self):
        row = self.reference()
        row["button"] = {"border": 3}
        self.assertEqual(button_label_box(row, 2), rect(31, 6, 180, 40))
        with self.assertRaises(AssertionError):
            button_label_box(row, 9)
        row["button"]["border"] = 1
        self.assertEqual(button_label_box(row, 9), rect(29, 6, 184, 40))

    def test_disabled_expanded_button_keeps_its_aria_state(self):
        button = dict(expanded="true", disabled=False, ariaDisabled="true")
        node = dict(expanded=True, disabled=True)
        check_expanded_button(button, node, 7)
        with self.assertRaises(AssertionError):
            check_expanded_button(button, dict(node, expanded=False), 7)
        with self.assertRaises(AssertionError):
            check_expanded_button(button, node, 8)

    def test_short_label_retains_intrinsic_width_and_mirrors(self):
        row = self.reference()
        for direction, left in [("rtl", 101), ("ltr", 85)]:
            row["dir"] = direction
            line = rect(left, 16, 40)
            row["runs"] = [dict(run(line, line), font=[14, 600, 20])]
            self.assertEqual(button_label_box(row, 6), rect(left, 16, 40, 20))
            with self.assertRaises(AssertionError):
                button_label_box(row, 0)


class MenuSubtitles(unittest.TestCase):
    def reference(self):
        title = rect(58, 6, 40)
        top = rect(22, 26, 76, 13)
        last = rect(45, 40, 53, 13)
        return dict(
            dir="ltr", box=rect(14, 0, 116, 60),
            parts=[
                dict(kind="fui-MenuItem__content", box=rect(20, 6, 80, 48)),
                dict(kind="fui-MenuItem__subText", box=rect(22, 26, 76, 28)),
                dict(kind="fui-MenuItem__submenuIndicator", box=rect(104, 20, 20, 20)),
                dict(tag="svg", box=rect(104, 20, 20, 20)),
            ],
            runs=[
                dict(run(title, title), font=[14, 400, 20]),
                dict(run(rect(22, 26, 76, 27), last, top), font=[10, 400, 14]),
            ],
        )

    def test_subtitle_leading_edge_follows_provider_and_arrow_centers_on_stack(self):
        check_subtitle(self.reference(), "rtl", 2)
        for index in (1, 2):
            row = self.reference()
            row["parts"][index]["box"]["y"] += 1
            with self.assertRaises(AssertionError):
                check_subtitle(row, "rtl", 2)
        row = self.reference()
        row["runs"][1]["fragments"][0]["x"] -= 1
        with self.assertRaises(AssertionError):
            check_subtitle(row, "rtl", 2)


class WrappedPopup(unittest.TestCase):
    def test_submenu_heading_centers_two_lines_without_moving_the_first_command(self):
        caption = SEND + SUBTITLE + "F4"
        text = HEADING + "Mail" + caption
        for provider in ("ltr", "rtl"):
            line = rect(78, 112, 274, 16)
            year = rect(318 if provider == "rtl" else 78, 132, 34, 16)
            heading = dict(text=HEADING, dir=provider, padding=["8px", "8px"], box=[70, 114, 290, 32],
                           align="right" if provider == "rtl" else "left",
                           runs=[dict(run(rect(78, 112, 274, 36), line, year), text=HEADING, font=[12, 600, 20])])
            group = dict(text=text, dir=provider, box=[70, 114, 290, 130])
            items = [{}, {}, {}, dict(text="Mail", box=[70, 146, 290, 32]),
                     dict(text=caption, box=[70, 178, 290, 66])]
            state = dict(panels=[{}, dict(box=[65, 109, 300, 140])], headers=[heading], groups=[group], items=items)
            check_group(state, provider)
            for change in (dict(headers=[]), dict(groups=[dict(group, text="Mail" + caption)]),
                           dict(headers=[dict(heading, box=[70, 114, 290, 40])]),
                           dict(items=items[:3] + [dict(items[3], box=[70, 154, 290, 32]), items[4]])):
                with self.subTest(provider=provider, change=change), self.assertRaises((AssertionError, ValueError)):
                    check_group(dict(state, **change), provider)
            year["x"] += 1 if provider == "ltr" else -1
            with self.assertRaises(AssertionError):
                check_group(state, provider)

    def test_child_text_follows_the_panel_without_searching_for_a_better_match(self):
        line = rect(10, 8, 12)
        original = Image.new("RGB", (96, 96))
        moved = original.copy()
        original.putpixel((20, 16), (0, 32, 0))
        moved.putpixel((31, 24), (0, 32, 0))
        a = flow_crop(original, line, (0, 0), 2)
        b = flow_crop(moved, line, (5.5, 4), 2)
        c = flow_crop(moved, line, (5, 4), 2)
        baseline = {"line": (line, a, a)}
        for web, native, peaks in ((b, b, (0, 0)), (c, b, (32, 0)), (b, c, (0, 32))):
            row, = compare_flow(baseline, {"line": (line, web, native)})
            self.assertEqual((row["web"], row["native"]), peaks)
        for shift in ((5.25, 4), (-7, 0)):
            with self.assertRaises(AssertionError):
                flow_crop(moved, line, shift, 2)
        with self.assertRaises(AssertionError):
            list(compare_flow(baseline, {"line": (rect(11, 8, 12), b, b)}))

    def test_group_follows_the_provider_and_contains_two_adjacent_commands(self):
        title = SEND + SUBTITLE + "F4"
        group = dict(text="Mail" + title, dir="rtl", box=[70, 114, 290, 98])
        items = [{}, {}, {}, dict(text="Mail", box=[70, 114, 290, 32]),
                 dict(text=title, box=[70, 146, 290, 66])]
        state = dict(panels=[{}, {}], items=items, groups=[group])
        check_group(state, "rtl")
        check_group(dict(panels=[{}], groups=[]), "rtl")
        for change in (dict(panels=[{}]), dict(groups=[dict(group, dir="ltr")]),
                       dict(groups=[dict(group, box=[70, 114, 290, 100])]),
                       dict(items=items[:-1] + [dict(items[-1], box=[70, 148, 290, 66])])):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                check_group(dict(state, **change), "rtl")

    def test_flipped_submenu_uses_provider_edge_and_falls_back_above(self):
        for direction, width, left, side, x, y in (
            ("rtl", 900, 360, "left-start", 65, 109),
            ("rtl", 720, 270, "right-start", 403, 109),
            ("rtl", 590, 205, "top", 124, -1),
            ("ltr", 900, 402, "right-start", 535, 109),
            ("ltr", 720, 312, "left-start", 17, 109),
            ("ltr", 590, 247, "top", 166, -1),
        ):
            state = dict(width=width, trigger=[dict(box=[width/2-48, 72, 96, 32])],
                         placements=["bottom-start", side], items=[dict(box=[left+5, 109, 128, 32])],
                         panels=[dict(box=[left, 104, 138, 110]), dict(box=[x, y, 300, 110])])
            check_placement(state, direction, width, True)
            for change in (dict(width=width+1), dict(placements=["bottom-start", "bottom"]),
                           dict(panels=[state["panels"][0], dict(box=[x, y+1, 300, 110])])):
                with self.subTest(direction=direction, width=width, change=change), self.assertRaises(AssertionError):
                    check_placement(dict(state, **change), direction, width, True)

    def test_offscreen_panel_margin_does_not_inflate_area(self):
        for scale in (1, 2):
            diff = Image.new("L", (590*scale, 360*scale), 9)
            clipped = visible_crop(diff, (120, -5, 428, 113), scale)
            self.assertEqual(clipped.size, (308*scale, 113*scale))
            self.assertEqual(clipped.getextrema(), (9, 9))
            with self.assertRaises(AssertionError):
                visible_crop(diff, (20, -50, 40, -1), scale)

    def test_child_focus_tracks_the_wrapped_command_without_moving_the_panel(self):
        names = ("Share", "Rename", "Delete", "Mail", SEND + SUBTITLE + "F4")
        items = [dict(text=name, box=[12, 20 + i * 34, 290, 66 if i == 4 else 32])
                 for i, name in enumerate(names)]
        states = []
        for index in (0, 3, 4, 3, 0):
            ring = dict(visible=True, box=items[index]["box"], width="2px",
                        edge=["-2px"] * 4, color="rgb(255, 255, 255)")
            states.append(dict(items=items, focus=names[index], focusRing=ring, hashes=[str(index)] * 5,
                               panels=[dict(box=[402, 104, 138, 110]), dict(box=[535, 109, 300, 110])]))
        check_child(states, "dark")
        selected = states[2]
        for change in (dict(focus="Mail"), dict(focusRing=states[1]["focusRing"]),
                       dict(panels=[states[0]["panels"][0], dict(box=[535, 110, 300, 110])])):
            with self.assertRaises(AssertionError):
                check_child([*states[:2], dict(selected, **change), *states[3:]], "dark")

    def test_child_name_requires_all_three_strings_and_a_separate_shortcut(self):
        nodes = [dict(role="MenuItem" if i == 0 else "Label", focused=i == 0,
                      label=name, layoutBounds=rect(20, 10 * i, 80))
                 for i, name in enumerate((f"{SEND} {SUBTITLE} F4", "", SEND, SUBTITLE, "F4"))]
        focus, boxes = native_boxes(nodes, child=True)
        self.assertEqual(focus, SEND + SUBTITLE + "F4")
        self.assertEqual(boxes["labels"]["F4"], [20, 40, 80, 19])
        self.assertEqual(boxes["subtitle"][SUBTITLE], [20, 30, 80, 19])
        with self.assertRaises(AssertionError):
            native_boxes([*nodes[:-1], dict(nodes[-1], label="F2")], child=True)

    def test_child_trigger_cannot_stay_expanded_after_return(self):
        nodes = [dict(role="MenuItem" if i == 0 else "Label", focused=i == 0,
                      label=name, layoutBounds=rect(20, 10 * i, 80))
                 for i, name in enumerate(("Share", "", "Share", ""))]
        nodes[0].update(hasPopup=True, expanded=False)
        self.assertEqual(native_boxes(nodes, child=True)[0], "Share")
        nodes[0]["expanded"] = True
        with self.assertRaises(AssertionError):
            native_boxes(nodes, child=True)

    def test_trigger_icon_follows_local_dir_and_nested_slots_follow_provider(self):
        glyphs = [dict(text=name, dir=direction, box=[0, top, size, size])
                  for name, direction, top, size in zip(
                      GLYPHS, ("ltr", "ltr", "rtl", "rtl"), (8, 12, 40, 57), (20, 12, 20, 20), strict=True)]
        state = dict(popup="menu", expanded="true", panels=[{}, {}], glyphs=glyphs,
                     items=[dict(text=TITLE + SUBTITLE + "F2")], labels=[dict(box=[20, 40, 180, 54])],
                     mark=dict(visibility="hidden", box=[0, 42, 16, 16]))
        check_trigger_details(state, "rtl", "ltr")
        for change in [dict(expanded="false"), dict(mark=dict(state["mark"], visibility="visible")),
                       dict(glyphs=[dict(glyphs[0], dir="rtl"), *glyphs[1:]]),
                       dict(glyphs=[*glyphs[:3], dict(glyphs[3], box=[0, 40, 20, 20])])]:
            with self.assertRaises(AssertionError):
                check_trigger_details(dict(state, **change), "rtl", "ltr")

    def reference(self):
        line = rect(22, 30, 76)
        last = rect(58, 50, 40)
        sub = rect(22, 70, 76, 14)
        other = rect(0, 0, 14)
        runs = [dict(run(other, other), text=t) for t in ("Share", TITLE, SUBTITLE, "F2", "מחיקה")]
        runs[1] = dict(run(rect(22, 30, 76, 39), last, line), text=TITLE)
        runs[2] = dict(run(sub, sub), text=SUBTITLE)
        return dict(panels=[dict(box=[0, 0, 300, 144])], items=[{}, dict(box=[5, 24, 290, 66])],
                    labels=[{}, {}, dict(text=TITLE + SUBTITLE, dir="rtl", box=[20, 30, 80, 54]),
                            dict(text="F2", box=[10, 47, 14, 20])],
                    subtitle=[dict(text=SUBTITLE, box=[22, 70, 76, 14])], runs=runs)

    def test_rtl_lines_share_the_right_edge_and_shortcut_centers_on_both_labels(self):
        lines = wrapped_lines(self.reference())
        self.assertEqual(lines[2], ("text/1/line-1", rect(58, 50, 40)))
        for part, index in (("subtitle", 0), ("labels", 3)):
            state = self.reference()
            state[part][index]["box"][1] += 1
            with self.assertRaises(AssertionError):
                wrapped_lines(state)
        state = self.reference()
        only = rect(22, 30, 76)
        state["runs"][1] = dict(run(only, only), text=TITLE)
        with self.assertRaises(AssertionError):
            wrapped_lines(state)

    def test_shortcut_and_subtitle_have_distinct_native_bounds(self):
        nodes = [dict(role="MenuItem" if i == 0 else "Label", focused=False,
                      label=name, layoutBounds=rect(20, 10 * i, 80))
                 for i, name in enumerate((f"{TITLE} {SUBTITLE} F2", "", TITLE, SUBTITLE, "F2"))]
        _, boxes = native_boxes(nodes, wrapped=True)
        self.assertEqual(boxes["labels"][TITLE + SUBTITLE], [20, 10, 80, 19])
        self.assertEqual(boxes["subtitle"][SUBTITLE], [20, 30, 80, 19])
        self.assertEqual(boxes["labels"]["F2"], [20, 40, 80, 19])
        nodes[3], nodes[4] = nodes[4], nodes[3]
        with self.assertRaises(AssertionError):
            native_boxes(nodes, wrapped=True)


class MenuPointer(unittest.TestCase):
    def test_shortcut_hit_and_release_are_independent_of_row_hover(self):
        states = []
        for i, target in enumerate((None, None, (0, 9), (0, 9), (0, 9), (0, 9), (0, 9),
                                    (0, 1), (0, 1), (0, 8), (1, 3), (2, 5), None, None)):
            hits = [[dict(hover=(j, k) == target, active=i == 5 and (j, k) == target)
                     for k in range(12)] for j in range(3)]
            runs = [dict(box=rect(x, 10, 21)) for x in (90, 60, 20)]
            groups = [[dict(runs=runs)] * 12] * 3
            action = {"click": "Reverse"} if i else None
            if target:
                x = {2: 100, 3: 70, 7: 100, 8: 70, 9: 70, 10: 70, 11: 100}.get(i, 30)
                edge = {5: "pointerDown", 6: "pointerUp"}.get(i, "pointerMove")
                action = {edge: [x, 19]}
            elif i == 12:
                action = {"pointerMove": [8, 8]}
            states.append(dict(hit=hits, groups=groups, action=action, hashes=[0] * 5))
        check_pointer(states)
        for index, key, bad in [(4, "action", {"pointerMove": [100, 19]}),
                                (5, "hit", states[4]["hit"]), (6, "hashes", [1] * 5)]:
            changed = states.copy()
            changed[index] = {**states[index], key: bad}
            with self.assertRaises(AssertionError):
                check_pointer(changed)


class MenuHeadings(unittest.TestCase):
    def heading(self, *boxes):
        text = "ملفات (PDF)"
        left = min(b["x"] for b in boxes)
        right = max(b["x"] + b["width"] for b in boxes)
        total = rect(left, 18, right - left, max(b["y"] + b["height"] for b in boxes) - 18)
        title = dict(run(total, *boxes), text=text, font=[12, 600, 20])
        return dict(dir="rtl", align="left", box=rect(20, 20, 260, 32), padding=["8px"] * 2,
                    text=text, runs=[title])

    def test_short_heading_uses_local_direction_even_with_several_fragments(self):
        row = self.heading(rect(244, 18, 28, 16), rect(192, 18, 52, 16))
        self.assertEqual(heading_box(row, False), rect(192, 26, 80, 20))
        with self.assertRaises(AssertionError):
            heading_box(dict(row, dir="ltr"), False)

    def test_wrapped_heading_uses_full_inner_width_and_provider_alignment(self):
        row = self.heading(rect(28, 18, 211, 16), rect(28, 38, 52, 16))
        self.assertEqual(heading_box(row, True), rect(28, 16, 244, 40))
        with self.assertRaises(AssertionError):
            heading_box(dict(row, align="right"), True)
        with self.assertRaises(AssertionError):
            heading_box(self.heading(rect(28, 18, 211, 16), rect(220, 38, 52, 16)), True)
        with self.assertRaises(AssertionError):
            heading_box(row, False)


class MenuTextRanges(unittest.TestCase):
    def test_logical_order_does_not_set_the_left_edge(self):
        box = rect(28, 448, 81.09375)
        parts = [rect(28, 448, 32.5625), rect(68.109375, 448, 36.75),
                 rect(60.5625, 448, 7.546875), rect(104.859375, 448, 4.234375)]
        for order in (parts, list(reversed(parts))):
            self.assertEqual(text_lines(run(box, *order)), [box])

    def test_wrapped_second_line_has_its_own_extents(self):
        first = rect(30, 50, 140)
        last = rect(95, 70, 75)
        sample = run(rect(30, 50, 140, 39), first, rect(130, 70, 40), rect(95, 70, 35))
        self.assertEqual(text_lines(sample), [first, last])

    def test_touching_lines_are_separate(self):
        first, last = rect(2, 7, 45, 14), rect(2, 21, 18, 14)
        self.assertEqual(text_lines(run(rect(2, 7, 45, 28), last, first)), [first, last])

    def test_smaller_font_on_same_line(self):
        box = rect(4, 2, 100)
        self.assertEqual(text_lines(run(box, rect(4, 2, 36), rect(40, 4, 64, 14))), [box])

    def test_reject_missing_and_truncated_ranges(self):
        box = rect(0, 2, 42)
        for sample in (run(box), run(box, rect(0, 2, 40)), run(box, rect(0, 2, 0)),
                       dict(run(box, box), lines=2)):
            with self.subTest(sample=sample), self.assertRaises(AssertionError):
                text_lines(sample)


class MenuShortcuts(unittest.TestCase):
    def test_local_override_does_not_move_the_short_line(self):
        for direction, local, align, start in (("rtl", "ltr", "right", 68), ("ltr", "rtl", "left", 22)):
            with self.subTest(direction=direction):
                slot = dict(kind="fui-MenuItem__secondaryContent", align=align, box=rect(20, 6, 62, 40))
                long = rect(22, 8, 58, 16)
                short = rect(start, 28, 12, 16)
                row = dict(dir=local, parts=[slot], runs=[run(rect(22, 8, 58, 36), long, short)])
                check_shortcut(row, direction)
                short["x"] = 22 if start == 68 else 68
                with self.assertRaises(AssertionError):
                    check_shortcut(row, direction)

    def test_outside_edge_is_not_padding(self):
        slot = dict(kind="fui-MenuItem__secondaryContent", align="right", box=rect(20, 6, 62, 20))
        line = rect(72, 8, 12, 16)
        with self.assertRaises(AssertionError):
            check_shortcut(dict(parts=[slot], runs=[run(line, line)]), "rtl")


class MenuSwitches(unittest.TestCase):
    def test_custom_icon_stays_at_provider_start(self):
        for direction, custom, checked, offset in (
            ("ltr", False, False, 1), ("ltr", False, True, 21),
            ("rtl", False, False, 21), ("rtl", False, True, 1),
            ("ltr", True, False, 1), ("ltr", True, True, 1),
            ("rtl", True, False, 21), ("rtl", True, True, 21),
        ):
            with self.subTest(direction=direction, custom=custom, checked=checked):
                track = dict(kind="fui-MenuItemSwitch__switchIndicator", box=rect(20, 6, 40, 20))
                glyph = dict(tag="svg", box=rect(20 + offset, 7, 18, 18))
                row = dict(checked=str(checked).lower(), parts=[track, glyph])
                check_switch(row, direction, custom=custom)
                for wrong in (rect(20 + offset, 7, 14, 14), rect(42 - offset, 7, 18, 18)):
                    glyph["box"] = wrong
                    with self.assertRaises(AssertionError):
                        check_switch(row, direction, custom=custom)


class SplitActions(unittest.TestCase):
    def test_secondary_subtitle_centers_a_command_but_not_a_submenu_trigger(self):
        title, subtitle = rect(16, 9, 30), rect(16, 29, 42, 14)
        group = rect(0, 0, 260, 52)
        split = dict(group=group, divider="1px", multiline=True, alignSelf="center")
        command = dict(href=None, box=rect(0, 3, 58, 46), split=split,
                       runs=[run(title, title), run(subtitle, subtitle)])
        trigger = dict(command, box=rect(0, 0, 75, 52), split=dict(split, multiline=False, alignSelf="auto"))
        beside_link = dict(command, box=rect(0, 0, 130, 52), split=dict(split, divider="auto", alignSelf="auto"))
        for k, row in [(1, command), (7, trigger), (13, beside_link)]:
            check_split_caption(row, k)
        for k, wrong in [(1, trigger), (7, command), (13, command),
                         (1, dict(command, box=rect(0, 0, 58, 46))),
                         (7, dict(trigger, box=rect(0, 3, 75, 46)))]:
            with self.assertRaises(AssertionError):
                check_split_caption(wrong, k)

    def test_link_and_command_get_distinct_element_ranks(self):
        text = rect(10, 6, 32)
        split = dict(group=rect(0, 0, 260, 32), divider="auto", multiline=False, alignSelf="auto")
        row = dict(tag="a", href="#docs", box=rect(130, 0, 130, 32), runs=[run(text, text)], split=split)
        check_split_link(row, 5)
        divided = dict(row, split=dict(split, divider="1px"), box=rect(216, 0, 44, 32))
        check_split_link(divided, 1)
        for k, wrong in [(1, row), (5, divided), (5, dict(row, box=divided["box"])),
                         (5, dict(row, href=None)), (5, dict(row, tag="div"))]:
            with self.assertRaises(AssertionError):
                check_split_link(wrong, k)

    def test_divider_uses_the_local_flex_start_and_physical_padding(self):
        for direction, padding, x in (
            ("ltr", ["0px", "6px"], 40), ("rtl", ["0px", "6px"], 64),
            ("ltr", ["6px", "0px"], 46), ("rtl", ["6px", "0px"], 70),
        ):
            row = dict(box=rect(40, 10, 31, 32), dir=direction, padding=padding, split=dict(divider="1px"))
            with self.subTest(direction=direction, padding=padding):
                self.assertEqual(split_divider(row), rect(x, 16, 1, 20))

    def test_icon_only_actions_follow_the_primary_subtitle(self):
        for k, line_height, multiline in ((5, 52, False), (7, 46, True)):
            height = 32 if multiline else line_height
            split = dict(multiline=multiline, alignSelf="center" if multiline else "auto",
                         group=rect(10, 10, 260, line_height))
            box = rect(239, 10 + (line_height - height) / 2, 31, height)
            row = dict(label="More", box=box, split=split, runs=[],
                       parts=[dict(kind="fui-MenuItem__submenuIndicator"), dict(kind="fui-Icon")])
            with self.subTest(k=k):
                check_split(row, k)
                for wrong in (dict(box=dict(box, width=39)), dict(label=None),
                              dict(parts=[dict(kind="fui-MenuItem__icon"), *row["parts"]]),
                              dict(split=dict(split, multiline=not multiline)),
                              dict(box=dict(box, height=46 if multiline else 32))):
                    with self.assertRaises(AssertionError):
                        check_split(dict(row, **wrong), k)


class MenuMarks(unittest.TestCase):
    def test_inline_glyph_and_reserved_column_use_independent_directions(self):
        text = rect(30, 6, 58)
        for direction, local, x, offset in (("ltr", "rtl", 238, 0), ("rtl", "ltr", 6, 4)):
            with self.subTest(direction=direction, local=local):
                slot = dict(kind="fui-MenuItem__checkmark", box=rect(x, 8, 16, 16))
                glyph = dict(kind="svg", tag="svg", box=rect(x + offset, 11, 12, 12))
                caption = dict(kind="fui-MenuItem__content", box=rect(26 if x == 6 else 6, 6, 228, 20))
                row = dict(box=rect(0, 0, 260, 32), parts=[slot, glyph, caption], dir=local,
                           visibility="visible", checked="true", runs=[run(text, text)])
                check_mark(row, 6, direction)
                for wrong in (dict(visibility="hidden"), dict(dir=direction), dict(checked="false")):
                    with self.assertRaises(AssertionError):
                        check_mark(dict(row, **wrong), 6, direction)
                with self.assertRaises(AssertionError):
                    check_mark(row, 6, local)


class MenuKeyboard(unittest.TestCase):
    def test_focus_ring_and_return_to_remembered_item(self):
        keys = ["Tab", *(["ArrowDown"] * 9), "End", "Home", "Tab", "ArrowDown", "Tab", "Shift+Tab", "Shift+Tab"]
        targets = [*range(10), 11, 0, 12, 13, 24, 13, 0]
        states = [dict(action=dict(key=key), direction="rtl", hashes=[str(row)] * 5,
                       focus=dict(index=row, color="rgb(0, 0, 0)", width="2px", visible=True, edge=["-2px"] * 4))
                  for key, row in zip(keys, targets, strict=True)]
        self.assertEqual(keyboard_actions(states, "light"), [{"key": "Tab"}, {"key": "Enter"}])
        with self.assertRaises(ValueError):
            keyboard_actions(states[:-1], "light")
        state = states[15]
        for invalid in (dict(index=12), dict(color="red"), dict(width="1px"), dict(visible=False), dict(edge=["0px"] * 4)):
            wrong = dict(state, focus=dict(state["focus"], **invalid))
            with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                keyboard_actions([*states[:15], wrong, states[-1]], "light")
        with self.assertRaises(AssertionError):
            keyboard_actions([*states[:15], dict(state, hashes=["different"] * 5), states[-1]], "light")


class MenuTriggers(unittest.TestCase):
    def test_submenu_title_and_subtitle_keep_separate_line_budgets(self):
        first, second, subtitle = rect(10, 5, 180), rect(10, 25, 40), rect(10, 45, 162, 14)
        parts = [dict(kind="fui-MenuItem__" + name) for name in ("content", "subText", "submenuIndicator")]
        parts.append(dict(kind="fui-Icon", tag="svg", box=rect(210, 5, 20, 20)))
        row = dict(text="Send a copy", trigger=dict(popup="menu", expanded="false", disabled=None),
                   runs=[run(rect(10, 5, 180, 39), first, second), run(subtitle, subtitle)], parts=parts)
        node = dict(hasPopup=True, expanded=False)
        check_submenu_label(node, row, 4)
        for bad in [dict(runs=[run(first, first), run(subtitle, subtitle)]),
                    dict(parts=parts[:1] + parts[2:]), dict(text="Unused")]:
            with self.assertRaises(AssertionError):
                check_submenu_label(node, dict(row, **bad), 4)

    def test_disabled_trigger_keeps_popup_state_and_visible_title(self):
        text = rect(120, 6, 54)
        row = dict(trigger=dict(popup="menu", expanded="false", disabled="true"),
                   runs=[dict(run(text, text), text="Options")], label="Save options",
                   split=dict(multiline=True), box=rect(102, 7, 88, 32),
                   parts=[dict(kind="fui-MenuItem__" + name)
                          for name in ("content", "submenuIndicator", "svg")])
        nodes = [dict(hasPopup=True, expanded=False), dict(type="span"), dict(type="span"),
                 dict(type="span", label="Options"), dict(type="span"), dict(type="div", role=None)]
        self.assertEqual(trigger_offsets(nodes, 0, 3, row), (2, 4, 5))
        for index, wrong in [(0, dict(expanded=True)), (0, dict(hasPopup=False)),
                             (3, dict(label="Save options"))]:
            bad = nodes.copy()
            bad[index] = dict(nodes[index], **wrong)
            with self.assertRaises(AssertionError):
                trigger_offsets(bad, 0, 3, row)
        with self.assertRaises(AssertionError):
            trigger_offsets(nodes, 0, 3, dict(row, box=rect(102, 0, 88, 46)))


class PopupEdgeOrderTests(unittest.TestCase):
    def test_raised_focus_preserves_caption_order(self):
        def row(y, labels, focused=False):
            command = dict(role="MenuItem", label=" ".join(labels), focused=focused, layoutBounds=rect(0, y, 100))
            content = [dict(role=None, label=s, bounds=rect(0, y, 90)) for s in [None, *labels]]
            return [command, *content]

        menu = [dict(role=None, bounds=rect(0, 0, 110)), dict(role="Menu", label="Actions")]
        share = row(5, CAPTIONS[:1], True)
        rest = row(39, CAPTIONS[1:3]) + row(73, CAPTIONS[3:])
        self.assertEqual(root_boxes(menu + rest + share), root_boxes(menu + share + rest))
        with self.assertRaises(AssertionError):
            root_boxes(menu + rest + row(5, CAPTIONS[:1]))
        with self.assertRaises(AssertionError):
            root_boxes(menu + rest + row(40, CAPTIONS[:1], True))


if __name__ == "__main__":
    unittest.main()
