"""Direction and timestamp controls for the submenu entrance scorer."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from PIL import Image

from menu_above_reference import background
from menu_child_endpoints import compare_lines
from menu_popup_direction import SEND, SUBTITLE
from menu_popup_motion import above_boxes, above_lines, check_reference, child_boxes, compare, edges


def reference(rtl):
    direction = "rtl" if rtl else "ltr"
    keys = ["ArrowLeft", "ArrowRight"]
    timing = {"duration": 1, "easing": "cubic-bezier(0, 0, 0, 1)", "delay": 0}
    frames = []
    for stage in ("open", "reopen"):
        for ms in (0, 1):
            x = 100 + (10 if rtl else -10) * (1 - ms)
            frames.append(dict(stage=stage, ms=ms, dir=direction, timing=[timing] * 2,
                               focus="Mail", opacity=ms, box=[x, 80, 138, 76],
                               labels=[dict(label="Mail"), dict(label="Link")], hashes=[str(ms)] * 5))
    return dict(version="9.75.0", theme="dark", scale=2, viewport=dict(width=900, height=360),
                motion="reduce", dir=direction, local="ltr" if rtl else "rtl",
                open=keys[not rtl], close=keys[rtl], states=frames,
                setup=["Tab"] + ["Enter"] * (2 if rtl else 3) + ["Tab"])


class SubmenuMotion(unittest.TestCase):
    def test_viewport_catches_changes_outside_every_menu_region(self):
        from gallery_pixels import check_viewport

        diff = Image.new("L", (100, 20), 8)
        issues = []
        diff.paste(9, (0, 0, 20, 1))
        self.assertEqual(check_viewport(diff, issues, "open", 1), [20, 9])
        self.assertEqual(issues, [])
        diff.putpixel((99, 19), 17)
        self.assertEqual(check_viewport(diff, issues, "open", 1), [21, 17])
        self.assertEqual(issues, [["open", 1, "viewport", 21]])

    def test_same_viewport_uses_the_original_line_coordinates_and_full_margin(self):
        for scale in (1, 2):
            before = Image.new("RGB", (590*scale, 360*scale), "white")
            after = before.copy()
            lines = [(str(i), dict(x=100, y=12+i*20, width=40, height=10)) for i in range(5)]
            # Just outside the second line's margin there is no signal.
            after.putpixel((96*scale - 1, 32*scale), (0, 0, 0))
            self.assertFalse(any(r["peak"] for r in compare_lines(before, after, lines, lines, scale)))
            after.putpixel((96*scale, 32*scale), (255, 254, 255))
            rows = compare_lines(before, after, lines, lines, scale)
            self.assertEqual([r["peak"] for r in rows], [0, 1, 0, 0, 0])
            shifted = deepcopy(lines)
            shifted[1][1]["x"] += 1/64
            with self.assertRaises(ValueError):
                compare_lines(before, after, lines, shifted, scale)
            with self.assertRaises(ValueError):
                compare_lines(before, after, lines[:-1], lines[:-1], scale)
            with self.assertRaises(ValueError):
                compare_lines(before, after, lines, lines, 3-scale)

    def test_line_budget_catches_a_defect_hidden_in_a_large_slot(self):
        state = dict(ms=0, stage="open", box=[100, -1, 300, 110],
                     labels=[dict(label="caption", box=[110, 44, 250, 54])])
        line = dict(x=116, y=64, width=92, height=20)
        result = dict(behavior="rust", requiresVm=False,
                      steps=[dict(action="tree", elements=[], ok=True)])
        Path("target").mkdir(exist_ok=True)
        with TemporaryDirectory(dir="target") as folder:
            root = Path(folder)
            web = root / "web"
            web.mkdir()
            native = Image.new("RGB", (590, 360), "white")
            native.save(web / "case-open-0.png")
            # The 4px padding gives the line a 100 x 28 crop. Exactly 28
            # changed pixels pass, but the next pixel must fail that line.
            for count in (28, 29):
                native.paste((246, 255, 255), (116, 64, 116+count, 65))
                native.save(root / "case-open-0.png")
                matrix = SimpleNamespace(root=root, report=dict(issues=[], cases={}), regions=lambda *args: [])
                compare(matrix, result, "case", web / "case.json", [state], 1, [{"tree": True}],
                        viewport=(590, 360), boxes=lambda _: [state["box"], state["labels"][0]["box"]],
                        lines=lambda _: [("line-1", line)])
                self.assertEqual(matrix.report["issues"],
                                 [] if count == 28 else [["case", 0, "line-1", "pixels", 29, None]])
                panel = matrix.report["cases"]["case"]["frames"][0]["regions"][0]
                self.assertEqual(panel["bounds"], [96, 0, 404, 113])
                self.assertEqual(panel["expected"], (100, -1, 400, 109))

    def test_local_direction_difference_stays_under_the_fading_panel(self):
        a = Image.new("RGB", (8, 4), "white")
        b = a.copy()
        b.putpixel((2, 1), (155, 185, 235))
        bounds = (2, 1, 3, 2)
        base = bounds, [im.crop(bounds).tobytes() for im in (a, b)]
        b.putpixel((2, 1), (205, 220, 245))
        self.assertEqual(background([a, b], base, .5), (bounds, 0))
        with self.assertRaises(AssertionError):
            background([a, b], base, 1)
        b.putpixel((3, 1), (205, 220, 245))
        with self.assertRaises(AssertionError):
            background([a, b], base, .5)

    def test_above_keeps_the_negative_top_and_moves_all_five_lines_together(self):
        data = reference(True)
        data.update(viewport=dict(width=590, height=360), anchor=[210, 109, 128, 32])
        for state in data["states"]:
            y = 9 - 10 * state["ms"]
            labels = [
                dict(label="Mail", box=[135, y+11, 278, 20]),
                dict(label=SEND+SUBTITLE, box=[155, y+45, 258, 54]),
                dict(label=SUBTITLE, box=[157, y+85, 254, 14]),
                dict(label="F4", box=[135, y+62, 16, 20]),
            ]

            def run(text, right, top, size, height, count=1):
                fragments = [dict(x=right-10, y=y+top+i*height, width=10, height=height)
                             for i in range(count)]
                return dict(text=text, font=[size, 400, height], fragments=fragments,
                            lines=count, box=dict(fragments[0], height=count*height))

            runs = [run("Mail", 411, 11, 14, 20), run(SEND, 411, 45, 14, 20, 2),
                    run(SUBTITLE, 411, 85, 10, 14), run("F4", 149, 62, 12, 20)]
            state.update(placement="top", box=[124, y, 300, 110], labels=labels, runs=runs)
            self.assertEqual(len(above_lines(state)), 5)

        def check(ref):
            check_reference(ref, "dark", 2, "reduce", 2, above=True)

        check(data)
        for bad in (dict(placement="left-start"), dict(box=[124, 0, 300, 110])):
            changed = deepcopy(data)
            for state in changed["states"][1::2]:
                state.update(bad)
            with self.assertRaises(AssertionError):
                check(changed)
        for change_slot in (True, False):
            changed = deepcopy(data)
            for state in changed["states"][::2]:
                if change_slot:
                    state["labels"][3]["box"][1] += 1
                else:
                    run = state["runs"][2]
                    run["box"]["y"] += 1
                    run["fragments"][0]["y"] += 1
            with self.assertRaises(AssertionError):
                check(changed)

    def test_above_uses_painted_bounds_for_each_slot_and_checks_focus(self):
        def node(y, label="", role=None, focus=False):
            return dict(role=role, label=label, focused=focus, layoutBounds={},
                        bounds=dict(x=124, y=y, width=20, height=10))

        nodes = [node(-1), node(4, "Share", "Menu"), node(4, "Mail", "MenuItem", True),
                 node(10), node(10, "Mail"), node(36, f"{SEND} {SUBTITLE} F4", "MenuItem"),
                 node(44), node(44, SEND), node(84, SUBTITLE), node(61, "F4")]
        self.assertEqual([b[1] for b in above_boxes(nodes)], [-1, 10, 44, 84, 61])
        nodes[2]["focused"] = False
        with self.assertRaises(AssertionError):
            above_boxes(nodes)

    def test_provider_controls_direction_when_trigger_disagrees(self):
        for rtl in (False, True):
            data = reference(rtl)
            mode = 2 if rtl else 3
            check_reference(data, "dark", 2, "reduce", mode)
            for field, value in (("local", data["dir"]), ("open", data["close"]), ("setup", ["Tab"])):
                with self.subTest(field=field, rtl=rtl), self.assertRaises(AssertionError):
                    check_reference({**data, field: value}, "dark", 2, "reduce", mode)
            # A reversed entrance with an unchanged final position must fail.
            for frame in data["states"][::2]:
                frame["box"][0] = 100 + (-10 if rtl else 10)
            with self.assertRaises(AssertionError):
                check_reference(data, "dark", 2, "reduce", mode)

    def test_flip_uses_panel_edge_and_keeps_the_provider_keys(self):
        for rtl in (False, True):
            data = reference(rtl)
            mode = 2 if rtl else 3
            data["viewport"]["width"] = 400
            data["anchor"] = [115 if rtl else 157, 80, 128, 32]
            x = 243 if rtl else 19
            for frame in data["states"]:
                frame["box"][0] = x + (-10 if rtl else 10) * (1 - frame["ms"])

            def check(sample):
                check_reference(sample, "dark", 2, "reduce", mode, narrow=True)

            check(data)
            for field, value in (("anchor", [120, 80, 128, 32]), ("open", data["close"])):
                with self.subTest(field=field, rtl=rtl), self.assertRaises(AssertionError):
                    check({**data, field: value})
            for frame in data["states"][::2]:
                frame["box"][0] = x + (10 if rtl else -10)
            with self.assertRaises(AssertionError):
                check(data)

    def test_reopen_checks_frames_and_timing_independently(self):
        data = reference(True)
        for field, value in (("ms", 10), ("timing", []), ("focus", "Share"), ("opacity", .1),
                             ("box", [109, 80, 138, 76]), ("hashes", ["other"] * 5)):
            changed = deepcopy(data)
            changed["states"][2][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                check_reference(changed, "dark", 2, "reduce", 2)

    def test_bounds_are_measured_on_painted_slots(self):
        def node(x, role=None, label=None, focused=False):
            return dict(role=role, label=label, focused=focused, layoutBounds={}, bounds=rect(x))

        def rect(x):
            return dict(x=x, y=80, width=100, height=20)

        nodes = [node(10), node(15, "Menu", "Share"), node(15, "MenuItem", "Mail", True),
                 node(21), node(23, label="Mail"), node(15, "MenuItem", "Link"),
                 node(21), node(23, label="Link")]
        self.assertEqual([b[0] for b in child_boxes(nodes)], [10, 21, 21])
        nodes[2]["focused"] = False
        with self.assertRaises(AssertionError):
            child_boxes(nodes)
        self.assertEqual(edges([10.25, 80, 100, 20], 2), (20, 160, 221, 200))


if __name__ == "__main__":
    unittest.main()
