"""Check pixel attribution in the Popover entrance diagnostic."""
import unittest

from PIL import Image

from popover_motion_delta import compare


class MotionDelta(unittest.TestCase):
    def test_changed_pixels_use_fixed_non_overlapping_regions(self):
        for scale in (1, 2):
            with self.subTest(scale=scale):
                web = Image.new("RGB", (160 * scale, 80 * scale))
                before, after = web.copy(), web.copy()
                # The panel is moving, so its center falls between CSS pixels.
                metrics = dict(x=20.75, y=10, width=120, height=60)
                x, y = round(80.75 * scale), 40 * scale
                before.putpixel((x, y), (0, 9, 0))
                before.putpixel((x, y + 1), (9, 0, 0))
                after.putpixel((x, y), (0, 10, 0))
                after.putpixel((x, y + 2), (8, 8, 8))
                for dx in (-50, -28, 28, 50):
                    after.putpixel((x + dx * scale, y), (0, 0, 9))
                self.assertEqual(compare(web, before, after, metrics, scale),
                                 dict(before=2, after=5, added=4, text=1, surround=2, outside=1))

    def test_rejects_missing_area(self):
        image = Image.new("RGB", (120, 80))
        metrics = dict(x=0, y=0, width=80, height=60)
        with self.assertRaises(AssertionError):
            compare(image, image, image, metrics, 1)
        with self.assertRaises(AssertionError):
            compare(image, image, image.resize((100, 80)), metrics, 1)
