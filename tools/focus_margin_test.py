"""Pixel budgets for the shared four-CSS-pixel focus margin."""
import unittest

from PIL import Image

from context_regions import context_bounds


class FocusMarginTest(unittest.TestCase):
    def test_corner_padding_cannot_hide_a_failure(self):
        for scale in (1, 2):
            size = 20 * scale
            image = Image.new("L", (size, size))
            image.paste(9, (0, 0, scale, 2 * scale))
            bounds = context_bounds(image.size, scale, (0, 0, 6, 6), 4)
            crop = image.crop(bounds)
            self.assertEqual(crop.size, (10 * scale, 10 * scale))
            self.assertGreater(sum(crop.histogram()[9:]) * 100, crop.width * crop.height)
            self.assertEqual(context_bounds(image.size, scale, (14, 14, 20, 20), 4),
                             (10 * scale, 10 * scale, size, size))

    def test_interior_and_original_card_margin(self):
        self.assertEqual(context_bounds((100, 100), 1.25, (12, 20, 40, 48), 4),
                         (10, 20, 55, 65))
        self.assertEqual(context_bounds((100, 100), 1, (12, 20, 40, 48), 8),
                         (4, 12, 48, 56))

    def test_entirely_outside_has_no_score(self):
        with self.assertRaises(ValueError):
            context_bounds((100, 100), 2, (54, 2, 64, 12), 4)
