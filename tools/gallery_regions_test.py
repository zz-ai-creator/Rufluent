"""Offline checks for gallery DOM region extraction."""
from pathlib import Path
import json
import tempfile
import unittest

from PIL import Image

from gallery_regions import annotate, collect, sha


class Regions(unittest.TestCase):
    def test_nested_geometry(self):
        state = {"rows": [{"name": "Tab", "bounds": [1, 2, 9, 10],
                           "a/b~": {"x": 0, "y": 1, "width": 2, "height": 4}}]}
        zones, skipped = collect(state, 30, 30, 2)
        self.assertFalse(skipped)
        self.assertEqual(zones, [{"name": "/rows/0/bounds · Tab", "box": [1, 2, 9, 10]},
                                 {"name": "/rows/0/a~1b~0 · Tab", "box": [0, 1, 2, 4]}])

    def test_clipped_and_offscreen(self):
        boxes = [[-4, 1, 3, 8], [-1, 1, 2, 8], [0, 0, 0, 0], [12, 0, 2, 1]]
        zones, skipped = collect([{"bounds": b} for b in boxes], 24, 20, 2)
        self.assertEqual(skipped, {"outside": 2, "empty": 1})
        self.assertEqual([z["box"] for z in zones], [boxes[1]])

    def test_invalid(self):
        for bad in ([1], [1, 2, -1, 1], [1, 2, True, 3], [1, 2, 3, float("nan")]):
            with self.assertRaises(ValueError):
                collect({"bounds": bad}, 100, 100, 1)

    def test_preserve_custom_probes(self):
        original = [{"name": "Paint", "box": [0, 0, 1, 1], "probes": [[0, 0]]}]
        row = {"web": "light-1.png", "regions": original}
        self.assertEqual(annotate([row]), {"preserved": 1})
        self.assertIs(row["regions"], original)

    def test_scale_and_hashes(self):
        root = Path("target/rust")
        root.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            pairs = []
            for scale in (1, 2):
                png = Path(tmp) / f"dark-{scale}-a.png"
                Image.new("RGB", (4 * scale, 5 * scale)).save(png)
                state = png.with_suffix(".json")
                state.write_text(json.dumps([{"bounds": [1, 1, 2, 3], "frames": [sha(png)] * 5}]))
                pairs.append(dict(web=str(png), state=str(state) + "#/0/frames"))
            with self.assertRaises(ValueError):
                annotate(pairs[:1])
            self.assertEqual(annotate([dict(x) for x in pairs]), {"annotated": 2, "addedRegions": 2})
            Image.new("RGB", (9, 10)).save(png)
            with self.assertRaisesRegex(ValueError, "dimensions"):
                annotate(pairs)
            with self.assertRaises(ValueError):
                annotate(pairs[::-1])


if __name__ == "__main__":
    unittest.main()
