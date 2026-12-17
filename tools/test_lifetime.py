"""Reject corrupted lifecycle evidence independently of menu differences."""
import json
from pathlib import Path
import unittest

from lifetime import dynamic_issues


class FieldLifetime(unittest.TestCase):
    def setUp(self):
        catalog = Path(__file__).resolve().parents[1] / "catalog"
        native = json.loads((catalog / "relations-quickjs.json").read_text())
        self.rows = native["cases"]["dynamic"]
        self.steps = native["dynamicSteps"]
        self.ref = json.loads((catalog / "relations-react.json").read_text())["cases"]["dynamic"]

    def issues(self):
        return dynamic_issues(self.rows, self.ref, self.steps)

    def test_recorded_trace(self):
        self.assertEqual(self.issues(), [])

    def test_remount_reuse(self):
        self.rows[6]["semantics"]["elementId"] = self.rows[0]["semantics"]["elementId"]
        self.assertIn(["dynamic", 6, "ID lifetime"], self.issues())

    def test_unstable_id(self):
        self.rows[1]["semantics"]["elementId"] = "unexpected"
        self.assertIn(["dynamic", 1, "ID lifetime"], self.issues())

    def test_stale_description(self):
        self.rows[1]["semantics"]["describedBy"] = "stale"
        self.assertIn(["dynamic", 1, "stale description"], self.issues())

    def test_reused_description(self):
        self.rows[6]["semantics"]["describedBy"] = self.rows[0]["semantics"]["describedBy"]
        self.assertIn(["dynamic", 6, "description identity"], self.issues())

    def test_missing_step(self):
        self.steps.pop()
        with self.assertRaises(ValueError):
            self.issues()


if __name__ == "__main__":
    unittest.main()
