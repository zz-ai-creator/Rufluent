import unittest

from slot_review import review


class SlotReviewTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(version="9.75.0", entries={
            "RExample": dict(review=["icon", "text"], rustSlots=["default"],
                             checkForwarding=dict(slots=["icon"]))
        })
        self.title = "# Fluent 9.75.0 review\n"
        self.row = "| RExample | text | - | - | icon | - | Root exposes icon |\n"

    def test_inventory(self):
        self.assertEqual(review(self.data, self.title + self.row),
                         {"default": 1, "composition": 0, "internal": 0, "forwarding": 1, "missing": 0})

    def test_stale_reviews(self):
        for change in ("", self.row * 2, self.row.replace("text", "icon"),
                       self.row.replace("| icon | - |", "| - | icon |"),
                       self.row.replace("RExample", "ROther")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(self.data, self.title + change)

    def test_no_default(self):
        self.data["entries"]["RExample"]["rustSlots"] = []
        with self.assertRaisesRegex(ValueError, "default"):
            review(self.data, self.title + self.row)

    def test_version(self):
        self.data["version"] = "9.75.1"
        with self.assertRaisesRegex(ValueError, "version"):
            review(self.data, self.title + self.row)


if __name__ == "__main__":
    unittest.main()
