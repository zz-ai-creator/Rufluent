import unittest

from menu_availability import button_indices


class ButtonSemanticsTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(label="Review", focus=True)]
        self.nodes = [dict(label="Review", role="Button", focused=True, disabled=True)]
        self.nodes.extend(dict(role=None, focused=False, accessibilityHidden=i != 3)
                          for i in range(1, 6))

    def test_focusable_disabled_button(self):
        self.assertEqual(button_indices(self.nodes, self.rows), {"Review": 0})

    def test_zero_focus(self):
        self.rows[0]["focus"] = self.nodes[0]["focused"] = False
        self.assertEqual(button_indices(self.nodes, self.rows), {"Review": 0})

    def test_duplicate_name_cannot_mask_an_extra_button(self):
        with self.assertRaises(AssertionError):
            button_indices(self.nodes + self.nodes, self.rows)

    def test_second_focus_outside_the_button(self):
        self.nodes.append(dict(role=None, focused=True))
        with self.assertRaises(AssertionError):
            button_indices(self.nodes, self.rows)

    def test_exposed_icon_or_wrapper(self):
        for offset in (1, 2, 4, 5):
            for field, value in (("accessibilityHidden", False), ("role", "Image")):
                nodes = [n.copy() for n in self.nodes]
                nodes[offset][field] = value
                with self.subTest(offset=offset, field=field), self.assertRaises(AssertionError):
                    button_indices(nodes, self.rows)


if __name__ == "__main__":
    unittest.main()
