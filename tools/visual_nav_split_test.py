"""Keep the geometry and reduced-motion reference checks independent of the CLI."""
import unittest

from nav_split_motion import NAMES, check_reference, control_groups, edge_error


def samples():
    states = []
    for i in range(35):
        move, phase = divmod(i-1, 4)
        controls = [dict(name=name, focused=False, current=None, pressed=None, box=[0, 0, 20, 20],
                         icon=n in (1, 3, 5, 6, 8, 9)) for n, name in enumerate(NAMES)]
        controls[0]["current"] = "page"
        controls[2]["href"] = "#drafts"
        controls[3]["pressed"] = "true" if i >= 28 else "false"
        controls[6]["pressed"] = "true"
        controls[9]["pressed"] = "false"
        if i >= 21:
            controls[([0]*4 + [1, 2, 3, 3, 4, 5, 6, 7, 8, 9])[i-21]]["focused"] = True
        rows = [dict(dir=direction, buttons=controls[a:b]) for a, b, direction in
                [(0, 2, "ltr"), (2, 4, "rtl"), (4, 7, "ltr"), (7, 10, "rtl")]]
        action = None if not i else [10, 10] if i <= 16 else [4, 4] if i <= 20 else "Tab"
        count = [1, 2, 3, 4, 2, 1][move] if 1 <= i <= 24 else 0
        timing = [dict(property="opacity", duration=0.01, easing="cubic-bezier(0.33, 0, 0.67, 1)")
                  for _ in range(count)]
        states.append(dict(rows=rows, action="Space" if i == 28 else action, timing=timing,
                           ms=0 if not i else phase*50 if i <= 24 else 150))
    return states


class SplitTests(unittest.TestCase):
    def test_paint_order_keeps_each_glyph_with_its_button(self):
        a = dict(id=5, role="Button")
        b = dict(id=7, role="Button")
        glyph = dict(id=8, role=None)
        self.assertEqual(control_groups([b, glyph, a], [5, 7]), [[a], [b, glyph]])
        with self.assertRaises(AssertionError):
            control_groups([a, a, glyph], [5, 7])

    def test_accumulated_edge_error(self):
        self.assertEqual(edge_error(dict(x=1, y=0, width=21, height=20), [0, 0, 20, 20]), 2)

    def test_missing_track(self):
        states = samples()
        check_reference(states, "reduce")
        with self.assertRaises(AssertionError):
            check_reference(states, "no-preference")
        states[9]["timing"].pop()
        with self.assertRaises(AssertionError):
            check_reference(states, "reduce")

    def test_keyboard_preserves_focus(self):
        states = samples()
        states[28]["rows"][1]["buttons"][1]["focused"] = False
        with self.assertRaises(AssertionError):
            check_reference(states, "reduce")

    def test_toggle(self):
        states = samples()
        states[28]["rows"][1]["buttons"][1]["pressed"] = "false"
        with self.assertRaises(AssertionError):
            check_reference(states, "reduce")
