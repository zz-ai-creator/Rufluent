"""Offline checks for per-entry mask matrices and legacy records."""
from pathlib import Path
import json
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from mask_matrix import MaskMatrix, validate
from spinners import scenario
from visual_matrix import digest


class MaskMatrixTest(unittest.TestCase):
    def setUp(self):
        base = Path("target/rust")
        base.mkdir(exist_ok=True, parents=True)
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cli = self.root / "cli"
        self.cli.write_bytes(b"test")
        self.entry = self.root / "App.rv"
        self.entry.write_text("example", encoding="utf8")
        self.item = dict(entry=str(self.entry), behavior="rust", engine="native", backend="ruvis",
                         ok=True, requiresVm=False, steps=[dict(action="screenshot", ok=True)])
        self.actions = [{"screenshot": (self.root / "A.png").as_posix()}]
        self.args = SimpleNamespace(cli=self.cli, renderer=self.root, reference=self.root,
                                    legacy=self.root, recheck=None)
        self.report = dict(cli=digest(self.cli), cases={}, issues=[])
        self.write("report.json", self.report)
        self.write("A.trace.json", self.item)
        self.write("A.json", self.actions)
        (self.root / "A.png").write_bytes(b"placeholder")
        self.out = self.root / "out"
        self.out.mkdir()
        temp = patch("tempfile.mkdtemp", return_value=str(self.out))
        temp.start()
        self.addCleanup(temp.stop)

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf8")

    def legacy(self):
        matrix = MaskMatrix("sample", self.args, self.entry)
        matrix.add("A", "light", 1, self.actions)
        return matrix

    def test_old_capture_runs_offline(self):
        with patch("subprocess.run", side_effect=AssertionError("No CLI expected")):
            matrix = self.legacy()
            self.assertEqual(matrix.run(), {"A": self.item})
            self.assertEqual(matrix.finish(), 0)
            self.assertFalse(matrix.read("report.json")["issues"])
            self.assertFalse(json.loads((self.out / "legacy.json").read_bytes())["recordedHostVerified"])
            matrix.report["issues"].append("changed")
            with self.assertRaises(ValueError):
                matrix.finish()

    def test_spinner_padding_fails_even_with_clean_original(self):
        from spinners import finish

        self.report["cases"]["A"] = [{}] * 16
        self.write("report.json", self.report)
        matrix = self.legacy()
        matrix.report["cases"]["A"] = [{}] * 16
        areas = [dict(name=str(i), flagged=False, over8=0) for i in range(33)]
        self.assertEqual(finish(matrix, {"A": areas}), 0)
        self.write("expanded.json", {"A": areas})
        areas[1].update(flagged=True, over8=9)
        with self.assertRaisesRegex(ValueError, "archived score"):
            finish(matrix, {"A": areas})
        self.write("expanded.json", {"A": areas})
        self.assertEqual(finish(matrix, {"A": areas}), 1)
        with self.assertRaisesRegex(ValueError, "Missing spinner regions"):
            finish(matrix, {"A": areas[:-1]})
        with self.assertRaisesRegex(ValueError, "Incomplete spinner"):
            finish(matrix, {})

    def test_missing_or_unexpected_evidence(self):
        matrix = self.legacy()
        with self.assertRaises(ValueError):
            matrix.add("A", "dark", 2, self.actions)
        extra = self.root / "B.png"
        extra.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            matrix.run()
        extra.unlink()
        (self.root / "A.png").unlink()
        with self.assertRaises(ValueError):
            matrix.run()

    def test_no_matrix_downgrade(self):
        self.write("matrix.json", [])
        with self.assertRaises(ValueError):
            self.legacy()

    def test_reject_changed_cli_and_scenario(self):
        self.write("A.json", [{"key": "Tab"}])
        with self.assertRaises(ValueError):
            self.legacy()
        self.cli.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "digest"):
            self.legacy()

    def test_validate_execution(self):
        for fields in (dict(entry=str(self.cli)), dict(ok=False), dict(requiresVm=True),
                       dict(engine="v8"), dict(steps=[]), dict(steps=[dict(action="inspect", ok=True)])):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                validate(dict(self.item, **fields), self.entry, self.actions)

    def test_clocks_keep_independent_origins(self):
        for motion, period in (("no-preference", 1500), ("reduce", 1800)):
            seen = set()
            for mid in (False, True):
                _, times, actions = scenario(self, "dark", 2, motion, mid)
                elapsed = 0
                snapshots = []
                for step in actions:
                    elapsed += step.get("advanceMs", 0)
                    if "screenshot" in step:
                        snapshots.append(elapsed)
                        seen.add(step["screenshot"])
                self.assertEqual(snapshots, list(times))
                self.assertEqual(snapshots[0], (period + 4) // 8 if mid else 0)
                self.assertLessEqual(snapshots[-1], period)
            self.assertEqual(len(seen), 9)


if __name__ == "__main__":
    unittest.main()
