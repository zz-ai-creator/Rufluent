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
             patch("subprocess.run", side_effect=AssertionError("Unexpected rebuild")), \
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

    def test_footer_uses_button_role_and_page_container(self):
        nodes = [dict(template=i, role=role, label=text) for i, role, text in (
            (40, None, None), (41, None, "2 of 3"), (42, "Button", "Next"), (44, None, "Next"))]
        for kind, label, target in (("PageCount", "2 of 3", 40), ("FooterButton", "Next", 42)):
            box = {"cls": "fui-TeachingPopoverCarousel" + kind, "text": label}
            match, = teaching.footer_targets(nodes, box)
            self.assertEqual(match["template"], target)

    def test_profiles_keep_provider_theme_separate_from_document_theme(self):
        jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale)
                for theme in ("light", "dark") for scale in (1, 2)]
        root = self.work / "saved"
        root.mkdir()
        (root / "light-matrix.json").write_text(json.dumps(jobs[:2]))
        (root / "light-matrix.trace.json").write_text('{"cases":[]}')
        (root / "dark-matrix.json").write_text(json.dumps(jobs[2:]))
        with patch.object(teaching, "prepare", return_value=(jobs, {})), \
             patch.object(teaching, "run_matrix", side_effect=AssertionError("Unexpected rebuild")):
            with self.assertRaisesRegex(AssertionError, "Changed profiles: .*dark-matrix"):
                teaching.suite("count", self.work, self.work, saved=root)
            # Old single-matrix recordings must still validate their dark document.
            (root / "matrix.json").write_text(json.dumps([dict(job, theme="light") for job in jobs]))
            with self.assertRaisesRegex(AssertionError, "Changed profiles: .*matrix.json"):
                teaching.suite("count", self.work, self.work, saved=root)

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
