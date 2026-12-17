"""Preserve repeated mismatches and reject geometry ledger drift."""
import json
from pathlib import Path
import unittest

from checkbox_samples import classify


class SampleClassification(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(Path("catalog/checkbox-binary-quickjs.json").read_bytes())
        self.item = self.report["cases"]["light-1"]["rest"]["comparisons"][0]

    def test_ledger(self):
        result = classify(self.report)
        self.assertEqual(result["counts"]["checked"], 112)
        self.assertEqual(sum(len(group["cases"]) for group in result["groups"]),
                         result["counts"]["top"] + result["counts"]["center"])

    def test_one_channel(self):
        before = classify(self.report)["counts"]
        self.item["colors"][1][0] = self.item["colors"][0][0].copy()
        self.item["colors"][1][0][1] ^= 1
        after = classify(self.report)["counts"]
        self.assertEqual(after["top"], before["top"] + 1)
        self.assertEqual(after["center"], before["center"])

    def test_stale_edges(self):
        self.item["box"]["x"] += 2
        with self.assertRaises(ValueError):
            classify(self.report)


if __name__ == "__main__":
    unittest.main()
