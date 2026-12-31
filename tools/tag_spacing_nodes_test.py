import unittest
from pathlib import Path

from tag_spacing_nodes import adjacent_titles


class AdjacentTitlesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.example = (root / "examples/tags/src/Spacing.rv").read_bytes()
        cls.jsx = (root / "tools/reference/tag_spacing.jsx").read_bytes()

    def test_only_react_boundaries_change(self):
        split = adjacent_titles(self.example, self.jsx)
        self.assertEqual(split.count(b"<!-- -->"), 18)
        self.assertEqual(split.replace(b"<!-- -->", b""), self.example)
        self.assertIn(b">Details<", split)

    def test_reject_missing_or_ambiguous_pair(self):
        for source, reference in (
            (self.example.replace(b"M Plain", b"Other"), self.jsx),
            (self.example + b">X Split<", self.jsx),
            (self.example, self.jsx.replace(b"{m} Plain", b"Plain")),
            (self.example, self.jsx + b">{m} Media<"),
        ):
            with self.subTest(), self.assertRaises(ValueError):
                adjacent_titles(source, reference)
