import unittest
from pathlib import Path
from unittest.mock import patch

from surface_states import restored


class RestoreTests(unittest.TestCase):
    def compare(self, web, native):
        records = [(Path("ref") / str(i), ["row"]) for i in range(len(web))]

        def read(path):
            return (web if path.parent.name == "ref" else native)[int(path.name)]

        with patch("surface_states.digest", side_effect=read):
            return restored(records, Path("actual"))

    def test_same_selection_survives_theme_toggle(self):
        self.assertTrue(self.compare("abcb", "xyzy"))
        self.assertFalse(self.compare("abcb", "xyzx"))
        self.assertFalse(self.compare("abcb", "xyzw"))
        self.assertFalse(self.compare("abcb", "xxxx"))

    def test_click_outside_restores_original(self):
        self.assertTrue(self.compare("abca", "xyzx"))
        self.assertFalse(self.compare("abca", "xyzy"))
        self.assertFalse(self.compare("abca", "xyzw"))

    def test_repeated_frames_and_missing_witness(self):
        self.assertFalse(self.compare("abbcb", "xywzy"))
        with self.assertRaises(AssertionError):
            self.compare("abcd", "xyzw")

    def test_reference_must_restore_rows(self):
        with self.assertRaisesRegex(AssertionError, "reference theme"):
            restored([(Path("a"), ["first"]), (Path("b"), ["changed"])], Path("actual"))
