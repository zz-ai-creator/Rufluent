"""Regression checks for grouped spin captures. No CLI or browser required."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import unittest
from unittest.mock import patch

import spin_batch
import spin_limits
import spin_release


def rows(extra=False):
    before = dict(stage="held", requests=[4, 5, 5], events=[])
    after = dict(before, stage="released", events=[dict(type="pointerup")])
    wait = dict(after, stage="waited", requests=before["requests"] + ([5] if extra else []))
    return [before, after, wait, dict(wait, stage="settled")]


class SpinBatchTest(unittest.TestCase):
    def test_one_matrix_per_template(self):
        args = argparse.Namespace(edit=[1, 2, 3], empty=[4, 5, 6], hold=[7, 8, 9], safety=10)
        groups = list(spin_batch.suites(args))
        hosts = Counter(spin_batch.entry_for(suite, flags) for _, _, suite, flags in groups)
        self.assertEqual(len({name for name, *_ in groups}), 11)
        self.assertEqual(hosts, {"App": 5, "Empty": 3, "Limits": 2, "Release": 1})

    def test_compatibility_release_keeps_one_history_per_contact(self):
        plans = list(spin_release.plans(True))
        self.assertEqual(len({key for key, *_ in plans}), 64)
        self.assertEqual(Counter((theme, scale) for _, theme, scale, _ in plans),
                         {profile: 16 for profile in product(("light", "dark"), (1, 2))})
        for _, _, _, actions in plans:
            contacts = [a["contact"] for a in actions if "contact" in a]
            self.assertEqual(contacts[0]["id"], contacts[-1]["id"])
            self.assertTrue(all(c["id"] != contacts[0]["id"] for c in contacts[1:-1]))
            self.assertEqual(actions[-2], {"advanceMs": 800})
            self.assertEqual(actions[-1], {"assertVisible": "Requests Upper:4|Upper:5|Upper:5|."})

    def test_repeated_requests_and_missing_pointerup_are_independent(self):
        check = spin_limits.release_check(rows(), rows(extra=True))
        self.assertTrue(check["nativeQuiet"] and check["pointerUpAtRelease"])
        self.assertFalse(check["referenceQuiet"])
        self.assertFalse(spin_limits.release_check(rows(extra=True), rows(extra=True))["nativeQuiet"])
        missing = rows()
        missing[1]["events"] = []
        self.assertFalse(spin_limits.release_check(missing, rows())["pointerUpAtRelease"])

    def test_mid_hold_repeats_cannot_hide_late_requests(self):
        trace = rows()
        trace[2]["requests"] = [4, 5, 5, 5]
        self.assertFalse(spin_limits.release_check(trace, rows())["nativeQuiet"])

    def test_strict_browser_match_does_not_override_release_safety(self):
        job = spin_batch.Job("limits", Path("."), spin_limits, {}, "test", "dark", 1, {}, [{"tree": True}])
        raw = dict(behavior="rust", execution="rust-view", requiresVm=False, steps=[dict(action="tree", ok=True)])
        report = dict(cases={}, issues=[])
        with patch.object(spin_limits, "score", return_value=spin_limits.release_check(rows(True), rows(True))):
            spin_batch.score([job], {"test": raw}, "rust-view", {"limits": report}, Counter())
        self.assertEqual(report["issues"][0][:2], ["test", "releaseSafety"])


if __name__ == "__main__":
    unittest.main()
