"""Exercise batch review without starting either renderer."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gallery_guide
import teaching


class TeachingReview(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()

    def batch(self, *names):
        args = ["teaching.py"]
        for name in names:
            args.extend(["--recheck", name, "web", "native"])
        with patch.object(teaching.sys, "argv", args), \
             patch.object(teaching.tempfile, "mkdtemp", return_value=self.work), \
             patch.object(teaching.subprocess, "run", side_effect=AssertionError("Unexpected rebuild")), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = teaching.main()
        return code, teaching.read(self.work / "groups.json")

    def test_mixed_examples_share_a_batch_and_preserve_failures(self):
        with patch.object(teaching, "suite", return_value={"issues": []}) as suite, \
             patch.object(gallery_guide, "review", return_value={"light-1": {"issues": [["icon"]]}}) as guide:
            code, groups = self.batch("default", "guide", "default")
        self.assertEqual(code, 1)
        self.assertEqual([g["issues"] for g in groups], [0, 1])
        self.assertFalse(any(g["pinned"] for g in groups))
        suite.assert_called_once()
        guide.assert_called_once()

    def test_changed_capture_does_not_hide_the_next_result(self):
        with patch.object(teaching, "suite", side_effect=[AssertionError("Changed files"), {"issues": []}]):
            code, groups = self.batch("default", "brand")
        self.assertEqual(code, 2)
        self.assertIn("Changed files", groups[0]["error"])
        self.assertEqual(groups[1]["issues"], 0)

    def test_reordered_actions_rejected_without_overwriting_files(self):
        states = [{"action": "start"}] + [{"action": "Tab"}] * 15
        web = {"scenario": "--default", "version": "9.75.0", "states": states}
        reference = self.work / "web"
        reference.mkdir()
        (reference / "light-1.json").write_text(json.dumps(web))
        path = self.work / "light-1.json"
        path.write_text('[{"key": "Escape"}]')
        before = path.read_bytes()
        with self.assertRaisesRegex(AssertionError, "Changed scenario"):
            teaching.prepare(self.work, reference, "--default", True)
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
