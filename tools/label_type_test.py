import unittest

from label_type import label_box


class LabelBoxTests(unittest.TestCase):
    def test_line_height_belongs_to_the_label_even_when_text_is_shorter(self):
        rows = [
            dict(role="Label", label="Account", layoutBounds=dict(x=286, height=24)),
            dict(role=None, label="Account", layoutBounds=dict(x=16, height=19)),
            dict(role="Label", label="Account", layoutBounds=dict(x=16, height=20)),
        ]
        self.assertEqual(label_box(rows, "Account", 0)["height"], 20)
        self.assertEqual(label_box(rows, "Account", 1)["height"], 24)
        rows[2]["layoutBounds"]["height"] = 21
        self.assertNotEqual(label_box(rows, "Account", 0)["height"], 20)
        with self.assertRaises(AssertionError):
            label_box(rows[:2], "Account", 0)
