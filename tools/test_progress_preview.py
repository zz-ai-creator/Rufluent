"""The reusable preview must receive the same motion settings as the CLI."""
import unittest

from preview import options


class ProgressPreviewTest(unittest.TestCase):
    def test_timeline_and_preference(self):
        for mode in ("system", "reduce", "no-preference"):
            cmd = ["ruvue", "tree", "App.ruvue", "--motion", mode,
                   "--advance-ms", "750", "--scale", "2", "--json"]
            self.assertEqual(options(cmd), dict(command="tree", motion=mode, advanceMs=750, scale=2.0))

    def test_absent_options_do_not_override_preferences(self):
        self.assertEqual(options(["ruvue", "render", "App.ruvue", "--json"]), {"command":"render"})

    def test_invalid_time_is_not_rounded(self):
        with self.assertRaises(ValueError):
            options(["ruvue", "tree", "App.ruvue", "--advance-ms", "2.5"])
