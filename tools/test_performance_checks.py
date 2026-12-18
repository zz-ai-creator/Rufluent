import json
from pathlib import Path
import unittest

from performance_checks import issues


class PerformanceEvidence(unittest.TestCase):
    def setUp(self):
        root = Path("target/performance")
        if not (root / "performance-geometry-quickjs.json").exists():
            root = Path("catalog")
        self.base = json.loads((root / "performance-geometry-quickjs.json").read_bytes())
        self.candidate = json.loads((root / "performance-candidate-quickjs.json").read_bytes())

    def check(self):
        return list(issues("quickjs", self.base, self.candidate))

    def test_complete(self):
        self.assertEqual(self.check(), [])

    def test_wrong_image_with_zero_count(self):
        self.candidate["frames"]["batch"]["rgb"] = "0" * 64
        self.assertIn("candidate mismatch batch", self.check())

    def test_one_pixel(self):
        self.base["changedPixelsByFrame"]["control"][1] = 1
        self.assertIn("control mismatch control", self.check())

    def test_mixed_cli(self):
        self.candidate["baselineCli"] = "0" * 64
        self.assertIn("different reference CLI", self.check())

    def test_wrong_order(self):
        self.candidate["pressed"].reverse()
        self.assertIn("wrong button payloads", self.check())

    def test_missing_frame(self):
        del self.candidate["frames"]["edit"]
        self.assertIn("missing or reordered frames", self.check())


if __name__ == "__main__":
    unittest.main()
