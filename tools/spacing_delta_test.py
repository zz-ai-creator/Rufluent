import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from spacing_delta import audit, compare


class PositionDelta(unittest.TestCase):
    def test_same_total_can_hide_moved_errors(self):
        reference = Image.new("RGB", (4, 2))
        old, new = reference.copy(), reference.copy()
        old.putpixel((0, 0), (9, 0, 0))
        new.putpixel((0, 0), (8, 8, 8))
        old.putpixel((2, 1), (0, 9, 0))
        new.putpixel((2, 1), (0, 9, 0))
        new.putpixel((3, 1), (0, 0, 9))
        self.assertEqual(compare(reference, old, new), dict(
            before=2, after=2, remaining=1, added=1, removed=1, added_bounds=(3, 1, 4, 2)))

    def test_unchanged_pixels_have_no_added_bounds(self):
        reference = Image.new("RGB", (3, 1), "white")
        image = Image.new("RGB", reference.size, "black")
        self.assertEqual(compare(reference, image, image), dict(
            before=3, after=3, remaining=3, added=0, removed=0, added_bounds=None))

    def test_reject_partial_viewport(self):
        image = Image.new("RGB", (3, 1))
        smaller = image.crop((0, 0, 2, 1))
        for pair in [(image, smaller), (smaller, image)]:
            with self.assertRaises(ValueError):
                compare(image, *pair)

    def test_reject_duplicate_modes_before_reading(self):
        with self.assertRaises(ValueError):
            audit(Path(), Path(), Path(), ["restore"])

    @patch("spacing_delta.read", return_value={"states": [{"rows": [{"name": "label"}]}]})
    def test_inputs_must_describe_the_same_entry(self, _read):
        first = dict(entry="A.rv", capture="a", source={"path": "A.rv", "sha256": "old"})
        for mismatch in [dict(entry="B.rv"), dict(source={"path": "A.rv", "sha256": "new"})]:
            with patch("spacing_delta.inputs", side_effect=[first, {**first, **mismatch}]):
                with self.assertRaises(ValueError):
                    audit(Path(), Path(), Path())


if __name__ == "__main__":
    unittest.main()
