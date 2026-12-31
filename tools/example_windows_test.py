"""Regression tests for multiple independent scenarios on one example window."""
import csv
from pathlib import Path
import tempfile
import unittest

import example_windows as windows


class ExampleScenarios(unittest.TestCase):
    def test_local_inputs_and_scenario_are_frozen_before_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "src/icons").mkdir(parents=True)
            names = ["Cargo.toml", "src/App.rv", "src/Row.rv", "src/main.rs",
                     "src/icons/photo.svg", "Actions.json"]
            for name in names:
                (base / name).write_bytes(b"original")
            scenario = base / names[-1]
            job = dict(packageRoot=str(base), inputs=windows.package_inputs(base),
                       scenarioHash=windows.digest(scenario))
            windows.check_inputs(job, scenario)
            for name in names:
                with self.subTest(name=name):
                    (base / name).write_bytes(b"changed")
                    with self.assertRaisesRegex(ValueError, Path(name).name):
                        windows.check_inputs(job, scenario)
                    (base / name).write_bytes(b"original")
            extra = base / "src/icons/missing.png"
            extra.write_bytes(b"newly available")
            with self.assertRaisesRegex(ValueError, "missing.png"):
                windows.check_inputs(job, scenario)
            extra.unlink()
            (base / "src/Row.rv").unlink()
            with self.assertRaisesRegex(ValueError, "Row.rv"):
                windows.check_inputs(job, scenario)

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
