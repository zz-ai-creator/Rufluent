"""Protect the per-button pixel budget during partial navigation reveals."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from nav_category_motion import compare
from visual_nav_category_test import partial


def score(over, scale=1, height=40):
    tree, rows = partial()
    tree[2]["layoutBounds"]["y"] = rows[0]["tail"][1] = 60 + height
    zones = []
    report = dict(cases={}, issues=[])
    matrix = SimpleNamespace(root=Path(), report=report, regions=lambda *args: zones)
    result = dict(behavior="rust", requiresVm=False, steps=[dict(action="tree", ok=True, elements=tree)])
    web = Image.new("RGB", (540*scale, 212*scale))
    native = web.copy()
    for i in range(over):
        native.putpixel((40*scale + i % (160*scale), 66*scale + i // (160*scale)), (0, 9, 0))
    with patch("nav_category_motion.Image.open", side_effect=[web, native]):
        compare(matrix, result, "case", Path("web/case.json"), [dict(rows=rows)], scale, [dict(tree=True)])
    return report["issues"], zones, report["cases"]["case"]["frames"][0]


class VisibleItemTests(unittest.TestCase):
    def test_item_fails_even_when_full_reveal_passes(self):
        for scale in (1, 2):
            over = 161 * scale**2
            issues, zones, frame = score(over, scale)
            self.assertEqual(issues, [["case", 0, "Drafts", over, None]])
            self.assertEqual(len(zones), 9)
            self.assertNotIn("Published", [area["name"] for area in zones])
            metrics = {item["name"]: item for item in frame["regions"]}
            self.assertEqual(metrics["Drafts"]["pixels"], 11904 * scale**2)
            self.assertEqual(metrics["Files reveal"]["pixels"], 21824 * scale**2)
            self.assertFalse(metrics["Files reveal"]["flagged"])

    def test_partial_button_keeps_its_natural_box_and_threshold(self):
        for over in (119, 120):
            issues, zones, frame = score(over, height=12)
            self.assertEqual(zones[-1], dict(name="Drafts", box=[20, 60, 240, 40], visibleHeight=12))
            self.assertEqual(frame["regions"][-1]["bounds"], [16, 56, 264, 104])
            self.assertEqual(bool(issues), over == 120)

    def test_full_reveal_still_fails_in_parallel(self):
        issues, _, _ = score(220)
        self.assertEqual([row[2] for row in issues], ["Files reveal", "Drafts"])
