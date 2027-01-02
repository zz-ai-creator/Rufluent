import unittest
from pathlib import Path
from unittest.mock import patch

import component_pixels as audit


class ComponentPixelsTest(unittest.TestCase):
    def setUp(self):
        self.group = dict(directory=".", source="examples/x/src/App.rv", components=["RLabel"], pairs=[
            dict(id=key, variant=key, scale=int(key[-1]), native=key+".png", regions=[{"name": "label"}])
            for key in ("light-1", "light-2", "dark-1", "dark-2")])
        self.frames = {p["id"]: dict(regions=[dict(flagged=p["id"] == "dark-1")])
                       for p in self.group["pairs"]}

    def test_keep_untested_and_failed_separate(self):
        data = audit.inventory(["RLabel", "RButton"], [self.group], self.frames)
        self.assertEqual(data["RButton"], [])
        self.assertEqual(data["RLabel"][0]["flagged"], 1)
        self.assertEqual(data["RLabel"][0]["regions"], 4)

    def test_missing_scale_is_not_a_pass(self):
        self.group["pairs"].pop()
        with self.assertRaises(ValueError):
            audit.inventory(["RLabel"], [self.group], self.frames)

    def test_reject_wrong_entry_or_scale(self):
        for scale, name in [(2, "App.rv"), (1, "Other.rv")]:
            with patch.object(audit, "captures", return_value={
                    Path("light-1.png").resolve(): ("light-1", scale, Path("examples/x/src") / name)}):
                with self.assertRaises(ValueError):
                    audit.bind(self.group)

    def test_empty_regions_cannot_cover_a_variant(self):
        self.group["pairs"][-1]["regions"] = []
        with self.assertRaises(ValueError):
            audit.inventory(["RLabel"], [self.group], self.frames)

    def test_keep_first_failed_frame_id(self):
        data = audit.inventory(["RLabel"], [self.group], self.frames)
        self.assertEqual(data["RLabel"][0]["failedFrames"], ["dark-1"])
