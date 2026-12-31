import tempfile
import unittest
from pathlib import Path

from PIL import Image

from nested_provider import score


class NestedProviderTest(unittest.TestCase):
    def test_complete_blocks_including_edges_and_alpha(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "probe.png"
            for scale in (1, 2):
                h, w = 60 * scale, 240 * scale
                image = Image.new("RGBA", (w, h * 3), "#0a0a0a")
                image.paste("#f0f0f0", (0, 2 * h, w, 3 * h))
                image.save(path)
                self.assertTrue(all(v["changed"] == 0 for v in score(path, scale).values()))
                with self.assertRaises(ValueError):
                    score(path, 3 - scale)
                image.paste("#f0f0f0", (0, h, w, 2 * h))
                image.putpixel((0, h - 1), (10, 10, 10, 254))
                image.putpixel((w - 1, 2 * h), (240, 240, 242, 255))
                image.save(path)
                self.assertEqual(score(path, scale), {
                    "webDark": dict(peak=1, changed=1),
                    "directionOnly": dict(peak=230, changed=w * h),
                    "webLight": dict(peak=2, changed=1),
                })


if __name__ == "__main__":
    unittest.main()
