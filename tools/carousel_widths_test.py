import unittest

from carousel_widths import extent, intersection


class CarouselCropTests(unittest.TestCase):
    def setUp(self):
        self.viewport = dict(x=24, y=72, width=360, height=96)

    def test_partially_visible_hidden_card_is_scored_at_both_edges(self):
        for start, left in ((380, 380), (-184, 24)):
            with self.subTest(start=start):
                card = dict(x=start, y=72, width=212, height=96, inert=True)
                self.assertEqual(intersection(card, self.viewport), [left, 72, 4, 96])

    def test_only_touching_is_not_an_intersection(self):
        for x in (-124, 384):
            self.assertIsNone(intersection(dict(x=x, y=72, width=148, height=96), self.viewport))

    def test_geometry_retains_full_width_and_negative_position(self):
        card = dict(x=-48, y=72, width=148, height=96)
        self.assertEqual(intersection(card, self.viewport), [24, 72, 76, 96])
        self.assertEqual(extent(card), (-48, 72, 148, 96, 100, 168))
