"""Regression tests for multiple independent scenarios on one example window."""
import csv
from pathlib import Path
import tempfile
import unittest

import example_windows as windows


class ExampleScenarios(unittest.TestCase):
    def test_trigger_coverage_requires_both_scripts(self):
        source = "examples/providers/src/Triggers.rv"
        job = dict(source=source, scenario=None, components=["DialogTrigger"])
        jobs = list(windows.additional_scenarios([job]))
        self.assertEqual([Path(j["scenario"]).name for j in jobs], ["Triggers.json", "TriggersDisabled.json"])
        primary, extra = [j["caseId"] for j in jobs]
        self.assertNotEqual(primary, extra)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for first, second in [(False, True), (True, False), (True, True), (True, None)]:
                with self.subTest(first=first, second=second):
                    cases = {primary: {"ok": first}}
                    if second is not None:
                        cases[extra] = {"ok": second}
                    expected = bool(first and second)
                    self.assertEqual(windows.report(out, jobs, cases, job["components"]), int(expected))
                    with (out / "coverage.csv").open(encoding="utf-8-sig", newline="") as file:
                        _, row = csv.reader(file)
                    self.assertEqual(row, ["RDialogTrigger", source if expected else "", source])


if __name__ == "__main__":
    unittest.main()
