"""Check that every replay uses a real tool and retains separate engine coverage."""
from pathlib import Path
import unittest

from recheck import commands, DUAL, SINGLE


class ReplayGroups(unittest.TestCase):
    def test_unique_invocations(self):
        seen = set()
        for group in [*DUAL, *SINGLE, "keyboard"]:
            for cmd in commands(group, "cli", "renderer"):
                self.assertTrue(Path("tools", cmd[0]+".py").is_file(), cmd)
                self.assertNotIn(tuple(cmd), seen)
                seen.add(tuple(cmd))

    def test_engine_coverage(self):
        for group in [*DUAL, "keyboard"]:
            calls = list(commands(group, "cli", "renderer"))
            q = [c for c in calls if "quickjs" in c]
            v = [c for c in calls if "v8" in c]
            self.assertTrue(q)
            self.assertEqual([[s if s != "quickjs" else "v8" for s in c] for c in q], v)
