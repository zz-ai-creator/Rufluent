import unittest
from PIL import Image, ImageChops
from type_matrix import flat_errors, pair_boxes, peak_channel


class TypeMatrixTest(unittest.TestCase):
    def test_displaced_icon_over_solid_fill_is_measured(self):
        web = Image.new("RGB", (9, 9), "white")
        web.putpixel((2, 4), (0, 0, 0))
        native = web.copy()
        native.putpixel((4, 4), (255, 205, 255))
        native.putpixel((6, 4), (254, 255, 255))
        diff = peak_channel(ImageChops.difference(web, native))
        self.assertEqual(flat_errors(web, diff).getextrema(), (0, 50))

    def test_missing_wrapper_must_not_wrap_around_to_last_node(self):
        nodes = [{"id": i, "role": "Link", "label": "Help", "type": "div",
                  "layoutBounds": {"x": i * 80, "width": 20}} for i in (2, 1)]
        self.assertEqual([b["x"] for b in pair_boxes(nodes, [("Link", "Help")])], [80, 160])
        with self.assertRaises(AssertionError):
            pair_boxes(nodes, [("Link", "Help", -1)])
        with self.assertRaises(AssertionError):
            pair_boxes(nodes[:1], [("Link", "Help")])
