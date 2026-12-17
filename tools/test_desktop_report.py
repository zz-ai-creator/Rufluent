"""Negative controls for the UIA report checker."""
from pathlib import Path
import unittest
import json
from desktop_focus import validate

from desktop_report import REQUIRED, review
from desktop_uia import source
from evidence import digest


class DesktopReport(unittest.TestCase):
    def setUp(self):
        self.name = "quickjs-software"
        self.manifest = dict(binaries={self.name:"ab"*32},sources={"entry":"cd"*32})
        self.record = dict(mode="exercise",binary="ab"*32,probe=digest(source),
                           launcher=digest(Path("tools/desktop_uia.py")),sources=self.manifest["sources"],
                           errors=[],results=dict.fromkeys(REQUIRED,True))

    def check(self):
        return review(self.name,self.record,self.manifest)

    def test_early_return(self):
        del self.record["results"]["tabToFirst"]
        self.assertEqual(self.check()["missing"], ["tabToFirst"])
        self.assertFalse(self.check()["passed"])

    def test_focus_state_does_not_prove_event(self):
        self.record["results"]["focusNotification"] = False
        self.assertFalse(self.check()["passed"])

    def test_different_binary(self):
        self.record["binary"] = "cc"*32
        with self.assertRaises(ValueError):
            self.check()

    def test_inspection_is_not_interaction(self):
        self.record["mode"] = "inspect"
        with self.assertRaises(ValueError):
            self.check()

    def test_unmeasured_capabilities(self):
        self.assertTrue(self.check()["passed"])
        for key in ["ime","screenReader"]:
            self.assertEqual(self.check()[key],"unverified")


class FocusEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("catalog/desktop-focus.json").read_bytes())

    def test_all_attempts(self):
        validate(self.data)

    def test_missing_run(self):
        self.data["runs"].pop(1)
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_false_pass(self):
        self.data["runs"][1]["cases"]["quickjs-software"]["summary"]["passed"] = True
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_rebuilt_window_evidence(self):
        baseline = None
        for key, expected in (("candidate",11),("quiet",16)):
            data = json.loads(Path(f"catalog/desktop-focus-{key}.json").read_bytes())
            validate(data)
            if baseline is None:
                baseline = data["configuration"]
            self.assertEqual(data["configuration"],baseline)
            self.assertEqual(data["configuration"]["host"],{})
            cases = [c for r in data["runs"] for c in r["cases"].values()]
            self.assertEqual(sum(c["summary"]["passed"] for c in cases),expected)
            for case in cases:
                self.assertIn("managedRouting",case["results"])
                self.assertEqual(case["probe"],digest(source))

    def test_managed_callback_accounting(self):
        result = self.data["runs"][-1]["cases"]["v8-gles"]["results"]
        result["managedRouting"] = dict(beforePid=0, otherProcess=0, unavailable=0,
                                        matchedProcess=result["managedCallbacks"]+1, cacheErrors=0)
        with self.assertRaisesRegex(ValueError, "routing counters"):
            validate(self.data)

    def test_missing_native_callback(self):
        self.data["runs"][-1]["cases"]["v8-gles"]["results"]["nativeFocusEvents"] = []
        with self.assertRaises(ValueError):
            validate(self.data)


if __name__ == "__main__":
    unittest.main()
