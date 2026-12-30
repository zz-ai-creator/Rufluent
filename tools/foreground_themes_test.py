"""Guard the foreground comparison against inactive overrides and clipped targets."""
from unittest import TestCase

from PIL import Image

from foreground_themes import STATES, crop, verify_palette


class ForegroundTests(TestCase):
    def palette(self):
        rows = {}
        for mode in ("custom", "standard", "restore"):
            for state in STATES:
                fg = "default" if mode == "standard" else "custom"
                row = {name: {"color": fg} for name in (
                    "Calendar", "Workspace", "Inbox", "Files", "Archive", "Design",
                    "Finance", "Details", "Symbol", "Dismiss")}
                row.update({name: {"color": "fixed"} for name in ("Home", "Locked", "Draft")})
                row["Projects"] = {"color": fg if state == "rest" else state}
                row["Arrow"] = {"color": "arrow-" + state}
                rows[mode+"-"+state] = {"row": row}
        return rows

    def test_inactive_override(self):
        rows = self.palette()
        verify_palette(rows)
        rows["standard-rest"] = rows["custom-rest"]
        with self.assertRaises(AssertionError):
            verify_palette(rows)

    def test_collapsed_pointer_states(self):
        rows = self.palette()
        for mode in ("custom", "restore"):
            rows[mode+"-press"]["row"]["Arrow"] = rows[mode+"-hover"]["row"]["Arrow"]
        with self.assertRaises(AssertionError):
            verify_palette(rows)

    def test_preserve_outer_margin_at_fractional_edges(self):
        image = Image.new("RGB", (64, 64))
        self.assertEqual(crop(image, (4.25, 4.5, 10, 10), 2).size, (37, 36))
        with self.assertRaises(AssertionError):
            crop(image, (3.75, 4.5, 10, 10), 2)
