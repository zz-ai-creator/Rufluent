"""The viewport, the expanded surface and the flat probes have separate limits."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from dialog_motion import compare


class DialogThresholds(unittest.TestCase):
    def score(self, count=0, border=False, flat=0, outside=0, offset=0):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / "web"
            web.mkdir()
            image = Image.new("RGB", (800, 520))
            image.save(web / "frame.png")
            # Exactly 100 by 100 with the four-pixel margin.
            for i in range(count):
                image.putpixel((96+i % 100, 96+i // 100), (0, 9, 0))
            if border:
                image.putpixel((95, 96), (255, 0, 0))
            for i in range(outside):
                image.putpixel((i % 800, i // 800), (0, 0, 9))
            image.putpixel((40, 260), (flat, 0, 0))
            image.save(root / "frame.png")
            report = dict(cases={}, issues=[])
            m = SimpleNamespace(report=report, root=root, regions=lambda *args: [])
            rect = dict(x=100, y=100, width=92, height=92)
            data = dict(ok=True, behavior="rust", requiresVm=False,
                        steps=[dict(ok=True, bounds=dict(rect, x=100+offset))])
            compare(m, data, "test", 1, web / "test.json", [dict(metrics=rect, stage="enter", ms=0)],
                    [(0, "frame.png")], 250, 1)
            return report["issues"]

    def test_inclusive_surface_budget_and_outer_margin(self):
        self.assertEqual(self.score(100, border=True), [])
        self.assertEqual(self.score(101), [["frame.png", 0, 101, 0]])

    def test_viewport_can_fail_outside_the_surface(self):
        self.assertEqual(self.score(outside=4160), [])
        self.assertEqual(self.score(outside=4161), [["frame.png", "viewport", 4161]])

    def test_exact_edge_and_both_flat_samples_are_required(self):
        self.assertEqual(self.score(flat=1), [])
        self.assertEqual(self.score(flat=2), [["frame.png", 0, 0, 2]])
        self.assertEqual(self.score(offset=1), [["frame.png", 1, 0, 0]])
