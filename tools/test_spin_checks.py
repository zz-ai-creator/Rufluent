import json
from pathlib import Path
import unittest

from spin_checks import compare, scenario


class SpinChecks(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("catalog/spin-button-react.json").read_bytes())["cases"]["light-1"]
        steps = [{"action": next(iter(s)), "ok": True} for s in scenario(self.case)]
        for step, row in zip(steps, self.case["rows"]):
            step.update(bounds=row["editor"], semantics=dict(
                valueMin=row.get("min"), valueMax=row.get("max"), valueNow=float(row["value"]),
                role="SpinButton", value=row["value"], readOnly=row.get("readOnly", False),
                disabled=row.get("disabled", False)))
        trace = iter(self.case["trace"] + self.case["edits"])
        for step in steps[len(self.case["rows"]):]:
            if step["action"] == "inspect":
                step["selection"] = {"display": next(trace)["value"]}
        events = [dict(sequence=i, name=name, args=[value]) for i, (name, value) in enumerate(
            [("change", n) for n in (2.25, 2, 4, 5, 0, 0.25)] +
            [("displayChange", s) for s in ("3.75", "bad", "9")], 1)]
        self.data = dict(steps=steps, events=events, diagnostics=[], ok=True)

    def test_exact(self):
        self.assertEqual(compare(self.data, self.case)["issues"], [])

    def test_independent_failures(self):
        self.data["steps"][0]["semantics"]["role"] = "TextInput"
        self.data["steps"][1]["bounds"] = {}
        self.data["steps"][-1]["selection"]["display"] = "5"
        self.data["events"].pop()
        self.assertEqual([i[1] for i in compare(self.data, self.case)["issues"]],
                         ["role", "editor", "trace", "events"])

    def test_missing_limit_is_not_zero(self):
        self.data["steps"][1]["semantics"]["valueMax"] = 0
        self.assertEqual(compare(self.data, self.case)["issues"], [["Small", "valueMax", 0, None]])

    def test_truncation(self):
        self.data["steps"].pop()
        with self.assertRaises(ValueError):
            compare(self.data, self.case)
