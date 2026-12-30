import unittest

from PIL import Image

from tree_direction import measure


class TreeDirectionTest(unittest.TestCase):
    def test_focus_margin_at_corner_only_counts_visible_pixels(self):
        for scale in (1, 2):
            with self.subTest(scale=scale):
                diff = Image.new("L", (20 * scale, 20 * scale))
                diff.paste(9, (8 * scale, 8 * scale, 9 * scale, 9 * scale))
                node = {"layoutBounds": dict(x=0, y=0, width=5, height=5)}
                items = []
                result = measure(diff, scale, items, "edge", [0, 0, 5, 5], node, True)
                self.assertEqual(result["area"], 81 * scale**2)
                self.assertEqual(result["over8"], scale**2)
                self.assertGreater(result["over8"] * 100, result["area"])
                self.assertEqual(result["flat"], [0])
                self.assertEqual(items[0]["box"], [0, 0, 5, 5])
