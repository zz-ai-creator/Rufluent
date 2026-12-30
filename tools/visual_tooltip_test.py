"""Exercise tooltip geometry and accessible text independently of the CLI."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from copy import deepcopy

from PIL import Image

from tooltip_direction import compare, validate
from context_regions import visible_crop
from tooltip_arrow import validate as validate_arrow
from tooltip_reflow import arrow_center_error, validate as validate_reflow


def accessibility(role, name, description=None, focused=False):
    return dict(role=role, name=name, description=description, focused=focused)


def trigger_row(focus):
    return [accessibility("button", f"Action {j}", f"Hint {j}", j == focus)
            for j in range(8)]


class TooltipDirectionTests(unittest.TestCase):
    def example(self):
        buttons = [[152 + 400*(j//4), 96 + 112*(j%4), 96, 32] for j in range(8)]
        return dict(buttons=buttons, focus=5, dir="rtl", action="Tab", parts=[],
                    tip=[408, 244, 240, 44],
                    ax=trigger_row(5)+[accessibility("tooltip", "Hint 5")])

    def test_start_in_rtl_is_the_right_edge(self):
        state = self.example()
        validate(state, 6)
        state["tip"][0] = state["buttons"][5][0]
        with self.assertRaises(AssertionError):
            validate(state, 6)

    def test_description_belongs_to_the_focused_button(self):
        state = self.example()
        state["ax"][5]["description"] = None
        with self.assertRaises(AssertionError):
            validate(state, 6)

    def test_escape_keeps_focus_and_hides_the_hint(self):
        state = dict(self.example(), action="Escape", dir=None, tip=None,
                     focus=7, ax=trigger_row(7))
        validate(state, 9)
        state["ax"][7]["focused"] = False
        with self.assertRaises(AssertionError):
            validate(state, 9)

    def score(self, *, shift=0, ink=0, hidden=False, arrow_ink=0):
        state = dict(self.example(), focus=7, tip=[538, 384, 124, 44],
                     ax=trigger_row(7)+[accessibility("tooltip", "Hint 7")],
                     parts=[dict(text="Hint", box=[550, 389, 100, 16]),
                            dict(text="7", box=[550, 405, 100, 16])])
        validate(state, 8)

        def layout(box):
            return dict(zip(("x", "y", "width", "height"), box, strict=True))

        nodes = [dict(template=j, role=a["role"].title(), label=a["name"],
                      description=a["description"], focused=a["focused"],
                      layoutBounds=layout(box), text=None)
                 for j, (a, box) in enumerate(zip(state["ax"], state["buttons"]+[state["tip"]], strict=True))]
        for part in state["parts"]:
            nodes.append(dict(role=None, text=part["text"], accessibilityHidden=hidden,
                              layoutBounds=layout(part["box"])))
        nodes[-1]["layoutBounds"]["x"] += shift
        result = dict(behavior="rust", requiresVm=False,
                      steps=[dict(action="tree", ok=True, elements=nodes)])
        matrix = SimpleNamespace(root=Path("native"), regions=lambda *args: [],
                                 report=dict(issues=[], cases={}))
        web = Image.new("RGB", (800, 520))
        native = web.copy()
        if ink:
            native.paste((9, 0, 0), (550, 405, 550+ink, 406))
        if arrow_ink:
            state["arrow"] = dict(box=[594, 421, 12, 12])
            native.paste((0, 9, 0), (598, 430, 598+arrow_ink, 431))
        with patch("tooltip_direction.Image.open", side_effect=[web, native]):
            compare(matrix, result, "light-1", Path("web/ref.json"), [state], [{"tree": True}], 1)
        return [item[2] for item in matrix.report["issues"]]

    def test_block_edges_use_the_original_one_pixel_limit(self):
        self.assertEqual(self.score(shift=1), [])
        self.assertEqual(self.score(shift=2), ["block-1"])

    def test_small_block_can_fail_inside_a_passing_popup(self):
        self.assertEqual(self.score(ink=16), [])
        self.assertEqual(self.score(ink=17), ["block-1"])

    def test_hidden_text_is_not_a_visible_block(self):
        self.assertEqual(self.score(hidden=True), ["Hint", "7"])

    def test_arrow_cannot_hide_in_the_exterior_or_padded_crop(self):
        self.assertEqual(self.score(arrow_ink=1), [])
        self.assertEqual(self.score(arrow_ink=2), ["arrow"])

    def test_offscreen_padding_does_not_increase_the_arrow_budget(self):
        diff = Image.new("L", (20, 20))
        diff.paste(9, (0, 0, 3, 1))
        crop = visible_crop(diff, (-4, -4, 16, 16))
        self.assertEqual(crop.size, (16, 16))
        self.assertGreater(sum(crop.histogram()[9:])*100, crop.width*crop.height)
        self.assertEqual(visible_crop(diff, (4, 4, 24, 24)).size, (16, 16))
        with self.assertRaises(ValueError):
            visible_crop(diff, (20, 1, 24, 8))


class ArrowTests(unittest.TestCase):
    def example(self):
        return dict(action="Tab", focus=2, dir="rtl",
                    buttons=[[212, 12+92*j, 96, 32] for j in range(4)],
                    ax=[accessibility("button", name, "Hint", name == "Share")
                        for name in ("Settings", "Reset", "Save", "Share")]
                       + [accessibility("tooltip", "Hint")],
                    tip=[129, 238, 179.4375, 28],
                    arrow=dict(placement="bottom-start", box=[254.23, 233, 12, 12]))

    def test_arrow_points_to_trigger_not_popup_center(self):
        state = self.example()
        validate_arrow(state, 3)
        state["arrow"]["box"][0] = 212
        with self.assertRaises(AssertionError):
            validate_arrow(state, 3)

    def test_gap_and_side_are_checked_independently(self):
        for field in ("gap", "side", "description"):
            state = self.example()
            if field == "gap":
                state["tip"][1] -= 6
                state["arrow"]["box"][1] -= 6
            elif field == "side":
                state["arrow"]["placement"] = "top-start"
            else:
                state["ax"][3]["description"] = None
            with self.subTest(field=field), self.assertRaises(AssertionError):
                validate_arrow(state, 3)

    def test_duplicate_titles_do_not_substitute_for_missing_button(self):
        state = self.example()
        state["ax"][1] = deepcopy(state["ax"][0])
        with self.assertRaises(AssertionError):
            validate_arrow(state, 3)


class ReflowTests(unittest.TestCase):
    def example(self, vertical):
        name = "مشاركة الملفات" if vertical else "Save changes"
        return dict(action={"scroll": 176} if vertical else {"width": 800},
                    width=600 if vertical else 800, scroll=176 if vertical else 0,
                    focus=0 if vertical else 1, dir="rtl" if vertical else "ltr",
                    buttons=[[132, 24 if vertical else 200, 96, 32], [480, 120, 96, 32]],
                    ax=[accessibility("button", "Save", "Save changes", not vertical),
                        accessibility("button", "Share", "مشاركة الملفات", vertical),
                        accessibility("tooltip", name)],
                    tip=[129, 66, 101.4375, 28] if vertical else [586, 120, 95.46875, 28],
                    arrow=dict(placement="bottom", box=[173.5, 61, 12, 12]) if vertical
                    else dict(placement="right-start", box=[581, 129, 12, 12]))

    def test_resolved_panel_cannot_keep_the_opening_arrow(self):
        for i, axis, stale in ((3, 1, 87), (8, 0, 674)):
            state = self.example(i == 3)
            validate_reflow(state, i)
            state["arrow"]["box"][axis] = stale
            with self.subTest(i=i), self.assertRaises(AssertionError):
                validate_reflow(state, i)

    def test_movement_keeps_the_focused_trigger_and_description(self):
        for field, value in (("focused", False), ("description", "Save changes")):
            state = self.example(True)
            state["ax"][1][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                validate_reflow(state, 3)

    def test_scroll_and_viewport_actually_changed(self):
        for i, key, old in ((3, "scroll", 80), (8, "width", 600)):
            state = self.example(i == 3)
            state[key] = old
            with self.subTest(key=key), self.assertRaises(AssertionError):
                validate_reflow(state, i)

    def test_low_contrast_arrow_uses_center_of_rotated_square(self):
        arrow = dict(box=[581, 129, 12, 12], width="8.46875px", height="8.46875px")
        square = dict(type="div", accessibilityHidden=True,
                      layoutBounds=dict(x=582.765625, y=130.765625, width=8.46875, height=8.46875))
        self.assertEqual(arrow_center_error([square], arrow), 0)
        square["layoutBounds"]["x"] += 93.46875
        self.assertEqual(arrow_center_error([square], arrow), 93.46875)
        self.assertIsNone(arrow_center_error([], arrow))
        self.assertIsNone(arrow_center_error([square, square], arrow))


if __name__ == "__main__":
    unittest.main()
