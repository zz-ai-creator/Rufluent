"""Offline checks for grouped SpinButton holds. No host or browser required."""
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import spin_hold_models as holds


class HoldModelsTests(unittest.TestCase):
    def test_trace(self):
        self.assertEqual(holds.requests_from("[]"), [])
        self.assertEqual(holds.requests_from("[4,4,5,]"), [4, 4, 5])
        self.assertEqual(holds.requests_from("[3.25,-1,0,]"), [3.25, -1, 0])
        for text in (None, "4,", "4,]", "[4]", "[,]", "[1,,]", "[nan,]", "[1e900,]"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                holds.requests_from(text)

    def batch(self, *args):
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        Path("target/rust").mkdir(parents=True)
        self.enterContext(patch("sys.argv", ["hold", "cli", "renderer", "reference", *args]))
        calls = self.enterContext(patch("subprocess.run", side_effect=AssertionError("Unexpected build")))
        self.addCleanup(calls.assert_not_called)
        return calls

    def test_repeat_is_offline_and_keeps_failures(self):
        self.batch("--recheck", "a", "--recheck", "b", "--recheck", "a")
        with patch.object(holds, "run", side_effect=[ValueError("invalid hash"), {"exit": 1}]) as run:
            self.assertEqual(holds.main(), 2)
        self.assertEqual([call.args[1] for call in run.call_args_list], [Path(s).resolve() for s in ("a", "b")])
        report, = Path("target/rust").glob("hold-batch-*/report.json")
        rows = json.loads(report.read_bytes())["results"]
        self.assertEqual([r["exit"] for r in rows], [2, 1])

    def test_archived_review_requires_capture(self):
        self.batch("--archived-sources")
        self.enterContext(patch("sys.stderr", StringIO()))
        with self.assertRaises(SystemExit) as error:
            holds.main()
        self.assertEqual(error.exception.code, 2)

    def test_cross_workspace_requires_recorded_inputs(self):
        self.batch("--archived-sources", "--recheck", "older/target/rust/record")
        Path("cli").write_bytes(b"fixture")
        for root in (Path("."), Path("older")):
            entry = root / holds.SOURCE
            entry.parent.mkdir(parents=True)
            entry.write_bytes(str(root).encode())
        self.assertEqual(holds.main(), 2)
        report, = Path("target/rust").glob("hold-batch-*/report.json")
        error = json.loads(report.read_bytes())["results"][0]["error"]
        self.assertIn("same HoldModel entry", error)

    def test_offline_never_falls_back_to_native_run(self):
        self.batch("--recheck", "missing")
        Path("cli").write_bytes(b"fixture")
        with patch.object(holds.VisualMatrix, "run", side_effect=AssertionError("native call")) as run:
            self.assertEqual(holds.main(), 2)
            run.assert_not_called()

    def test_differences_keep_failure_status(self):
        self.batch("--recheck", "old", "--recheck", "new")
        with patch.object(holds, "run", side_effect=[{"exit": 1}, {"exit": 0}]):
            self.assertEqual(holds.main(), 1)


if __name__ == "__main__":
    unittest.main()
