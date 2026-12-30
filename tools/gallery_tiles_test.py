"""Regression checks for the offline CSS tile audit."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from gallery_tiles import analyze, render, rgb


class Tiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir="target/rust")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pairs = []
        self.frames = []
        for scale in (1, 2):
            key = f"<{scale}>"
            web = self.root / f"web{scale}.png"
            native = self.root / f"native{scale}.png"
            im = Image.new("RGB", (5 * scale, 3 * scale))
            im.save(web)
            im.paste((0, 9, 0), (0, 0, im.width, im.height))
            im.putpixel((0, 0), (8, 8, 8))
            im.save(native)
            self.pairs.append(dict(id=key, scale=scale, web=str(web), native=str(native)))
            self.frames.append(dict(id=key, width=im.width, height=im.height, over8=im.width * im.height - 1,
                                    referenceSha256=hashlib.sha256(web.read_bytes()).hexdigest(),
                                    nativeSha256=hashlib.sha256(native.read_bytes()).hexdigest()))
        self.summary = dict(mode="browser", invalid=0, inputs=2, compared=2, over8=73)

    def run_batch(self):
        (self.root / "report.json").write_bytes(json.dumps(dict(summary=self.summary, frames=self.frames)).encode())
        (self.root / "pairs.json").write_bytes(json.dumps(self.pairs).encode())
        return analyze(self.root, 2)

    def test_runs_across_rows_and_partial_tiles(self):
        result, pairs = self.run_batch()
        self.assertEqual({(g["x"], g["y"]): g["over8"] for g in result["regions"]},
                         {(0, 0): 18, (2, 0): 20, (4, 0): 10, (0, 2): 10, (2, 2): 10, (4, 2): 5})
        render(result, pairs, self.root)
        self.assertIn("&lt;1&gt;", (self.root / "index.html").read_text(encoding="utf8"))
        with Image.open(self.root / "5-2.png") as image:
            self.assertEqual(image.size, (6, 2))
            self.assertEqual(image.getpixel((4, 0)), (0, 36, 0))

    def test_render_groups_by_source(self):
        result, pairs = self.run_batch()
        with patch("gallery_tiles.rgb", wraps=rgb) as decode:
            render(result, pairs, self.root)
            self.assertCountEqual([c.args[0] for c in decode.call_args_list],
                                  [p[k] for p in pairs for k in ("web", "native")])
        self.assertEqual(len(list(self.root.glob("*-*.png"))), 12)

    def test_changed_after_analysis(self):
        result, pairs = self.run_batch()
        Path(pairs[1]["native"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Capture changed"):
            render(result, pairs, self.root)

    def test_changed_image(self):
        Path(self.pairs[0]["native"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Capture changed"):
            self.run_batch()

    def test_duplicate(self):
        self.pairs[1]["id"] = self.pairs[0]["id"]
        with self.assertRaisesRegex(ValueError, "Frame IDs"):
            self.run_batch()

    def test_mixed_viewport(self):
        self.pairs[1]["scale"] = 1
        with self.assertRaisesRegex(ValueError, "viewport"):
            self.run_batch()

    def test_wrong_total(self):
        self.summary["over8"] += 1
        with self.assertRaisesRegex(ValueError, "batch total"):
            self.run_batch()


if __name__ == "__main__":
    unittest.main()
