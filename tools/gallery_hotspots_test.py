"""Small in-memory cases for the gallery region review."""
import unittest

from PIL import Image

from gallery_hotspots import measure


class Hotspots(unittest.TestCase):
    def test_translation_and_order(self):
        left = Image.new("RGB", (20, 10))
        right = left.copy()
        for x in (0, 10):
            right.putpixel((x, 1), (0, 0, 9))
            right.putpixel((x, 2), (8, 0, 0))
        row = dict(bounds="[0,0,10,10]", pixels=100, over8=1, different=2, peak=9)
        first = measure(left, right, row)
        self.assertEqual(first["untilFailure"], 1)
        self.assertEqual(first["key"], measure(left, right, dict(row, bounds="[10,0,20,10]"))["key"])
        self.assertNotEqual(first["key"], measure(right, left, row)["key"])
        right.putpixel((0, 1), (9, 0, 0))
        self.assertNotEqual(first["key"], measure(left, right, row)["key"])

    def test_corrupt_region(self):
        im = Image.new("RGB", (4, 4))
        row = dict(bounds="[0,0,4,4]", pixels=16, over8=1, different=0, peak=0)
        with self.assertRaises(ValueError):
            measure(im, im, row)
        with self.assertRaises(ValueError):
            measure(im, im, dict(row, bounds="[0,0,5,4]"))


if __name__ == "__main__":
    unittest.main()
