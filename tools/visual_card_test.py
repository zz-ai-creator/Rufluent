import unittest

from card_corners import check_column


class CardCorners(unittest.TestCase):
    def setUp(self):
        self.cards = []
        for name, label in (("Project", "Pin"), ("Review", None), ("Plan", None), ("Map", "View")):
            boxes = dict(card=[20, 68, 280, 132], preview=[20, 68, 280, 88], logo=[256, 112, 32, 32])
            item = dict(name=name, dir="ltr", boxes=boxes)
            if label:
                boxes["button"] = boxes["action"] = [24, 72, 96, 32]
                item.update(action=label, hit=True)
            self.cards.append(item)

    def test_provider_overrides_local_for_both_corners(self):
        check_column(self.cards, "rtl", "ltr")
        for slot, x in (("logo", 32), ("action", 200)):
            with self.subTest(slot=slot):
                box = self.cards[0]["boxes"][slot]
                old = box[0]
                box[0] = x
                with self.assertRaises(AssertionError):
                    check_column(self.cards, "rtl", "ltr")
                box[0] = old

    def test_swapped_actions(self):
        self.cards[0]["action"], self.cards[3]["action"] = "View", "Pin"
        with self.assertRaises(AssertionError):
            check_column(self.cards, "rtl", "ltr")
