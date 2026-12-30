"""Offline negative controls for the image and slider comparators."""
from pathlib import Path
import unittest

from PIL import Image

from helper_controls import compare_helpers, shot_trees


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.diff = Image.new("L", (200, 100))
        self.report = {"issues": []}
        self.state = dict(focused="Switch", domEvents=[], background="white")
        self.nodes = []
        for key, x, text in (("helper", 8, "Switch"), ("visible", 108, "Events L")):
            box = dict(x=x, y=20, width=80, height=32)
            self.state[key] = dict(**box, focused=x == 8, text=text)
            self.nodes.append(dict(role="Button" if x == 8 else None, label=text, text=text,
                                   type="button" if x == 8 else "span", focused=x == 8,
                                   disabled=False, accessibilityHidden=False, layoutBounds=box))

    def score(self):
        compare_helpers(self.report, Path("a.png"), self.state, {"a.png": self.nodes}, 1, self.diff, [])
        return self.report["issues"]

    def test_original_and_partial_metadata(self):
        self.state = {}
        self.assertFalse(self.score())
        self.assertNotIn("helpers", self.report)
        self.state["visible"] = {}
        with self.assertRaises(ValueError):
            self.score()

    def test_tree_must_precede_unique_capture(self):
        pair = [{"tree": True}, {"screenshot": "a.png"}]
        steps = [{"elements": self.nodes}, {}]
        self.assertEqual(shot_trees(pair, steps), {"a.png": self.nodes})
        with self.assertRaises(ValueError):
            shot_trees(pair * 2, steps * 2)

    def test_flat_and_region(self):
        self.diff.putpixel((8, 36), 2)
        self.diff.paste(9, (110, 25, 120, 30))
        self.assertEqual([row[1] for row in self.score()], ["helper", "visible"])

    def test_boundary(self):
        self.diff.putpixel((8, 36), 1)
        self.diff.paste(8, (110, 25, 120, 30))
        self.state["visible"]["x"] += 1
        self.assertFalse(self.score())

    def test_outside_controls(self):
        self.diff.paste(9, (0, 80, 200, 82))
        self.assertEqual(self.score(), [["a", "viewport", 400]])

    def test_behavior(self):
        self.nodes[0]["focused"] = False
        self.nodes[1]["text"] = "Events LE"
        self.state["visible"]["x"] += 2
        self.assertEqual(len(self.score()), 4)


if __name__ == "__main__":
    unittest.main()
