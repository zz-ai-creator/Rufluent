"""Guard exact cross-launch and restoration checks."""
import unittest

from PIL import Image

from avatar_badge_report import difference, stable_case


class AvatarStability(unittest.TestCase):
    def setUp(self):
        self.records = [
            {"round": i, "photo": {"count": 0}, "aboveFocus": {"count": 0},
             "focusAndControls": {"count": 11},
             "crossRun": {name: {"count": 0} for name in ("on", "off", "restored")}}
            for i in range(3)
        ]

    def test_complete(self):
        self.assertTrue(stable_case(self.records))
        self.assertFalse(stable_case(self.records[:2]))

    def test_photo_change(self):
        self.records[0]["photo"]["count"] = 1
        self.assertFalse(stable_case(self.records))

    def test_launch_change(self):
        self.records[1]["crossRun"]["on"]["count"] = 1
        self.assertFalse(stable_case(self.records))

    def test_missing_frame(self):
        del self.records[2]["crossRun"]["off"]
        self.assertFalse(stable_case(self.records))

    def test_single_channel(self):
        base = Image.new("RGB", (2, 3))
        other = base.copy()
        other.putpixel((1, 2), (0, 1, 0))
        self.assertEqual(difference(base, other),
                         {"count": 1, "peak": [0, 1, 0], "box": (1, 2, 2, 3)})
