"""Offline drawer grouping and evidence checks."""
import json
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch

from drawer_matrix import DrawerMatrix, focus_box, read, save
from ruvis_pin import digest
from visual_matrix_test import stub_host


class DrawerTests(unittest.TestCase):
    def setUp(self):
        base = Path("target/rust")
        base.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.host = stub_host(self, self.base)
        self.entry = self.base / "App.rv"
        self.entry.write_text("app", encoding="utf8")
        self.cli = self.base / "cli"
        self.cli.write_bytes(b"test")
        self.count = 0
        self.calls = []

    def folder(self, **kwargs):
        self.count += 1
        folder = self.base / str(self.count)
        folder.mkdir()
        return str(folder)

    def make(self, *args):
        with patch("drawer_matrix.tempfile.mkdtemp", side_effect=self.folder):
            matrix = DrawerMatrix(False, list(map(str, [self.cli, self.base, self.base, *args])))
        matrix.add(self.entry, "default", [{"key": "Tab"}], motion="no-preference")
        matrix.add(self.entry, "alternate", [{"advanceMs": 1}], "dark", 2)
        return matrix

    def reply(self, cmd, **kwargs):
        jobs = read(Path(cmd[cmd.index("--matrix") + 1]))
        self.calls.append(jobs)
        cases = []
        for job in jobs:
            steps = [dict(action=next(iter(a)), ok=True) for a in read(Path(job["scenario"]))]
            result = dict(self.host, entry=str(self.entry), behavior="rust", requiresVm=False,
                          engine="native", backend="ruvis", steps=steps)
            cases.append(dict(id=job["id"], exitCode=0, result=result))
        return CompletedProcess(cmd, 0, json.dumps(dict(ok=True, cases=cases)).encode(), b"")

    def collect(self):
        matrix = self.make()
        with patch("subprocess.run", side_effect=self.reply):
            self.assertEqual(matrix.finish(), 0)
        return matrix.root

    def test_one_call_per_source_and_no_offline_invocation(self):
        root = self.collect()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual([(j["theme"], j["scale"], j["motion"]) for j in self.calls[0]],
                         [("light", 1, "no-preference"), ("dark", 2, "reduce")])
        with patch("subprocess.run", side_effect=AssertionError("Offline only")):
            self.assertEqual(self.make("--recheck", root).finish(), 0)
            with self.assertRaises(ValueError):
                self.make("--legacy", root)

    def test_changed_source_or_report(self):
        root = self.collect()
        self.entry.write_text("changed", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Capture"):
            self.make("--recheck", root).finish()
        self.entry.write_text("app", encoding="utf8")
        save(root / "additional.json", {})
        with self.assertRaisesRegex(ValueError, "Additional"):
            self.make("--recheck", root).finish()

    def test_changed_step_and_reversed_matrix(self):
        root = self.collect()
        trace = root / "App.matrix.trace.json"
        receipt = trace.with_suffix(".pin.json")
        data = read(trace)
        data["cases"].reverse()
        save(trace, data)
        with self.assertRaisesRegex(ValueError, "Unverified"):
            self.make("--recheck", root).finish()
        # Exercise scenario checks separately with a matching trace digest.
        save(receipt, dict(read(receipt), trace=digest(trace)))
        with self.assertRaisesRegex(ValueError, "order"):
            self.make("--recheck", root).finish()
        data["cases"].reverse()
        data["cases"][0]["result"]["steps"][0]["ok"] = False
        save(trace, data)
        save(receipt, dict(read(receipt), trace=digest(trace)))
        save(root / "default.trace.json", data["cases"][0]["result"])
        with self.assertRaisesRegex(ValueError, "step"):
            self.make("--recheck", root).finish()

    def test_focus_margin_at_viewport_edges(self):
        self.assertEqual(focus_box(dict(x=1, y=0, width=25, height=18), 2), (0, 0, 60, 44))
        self.assertEqual(focus_box(dict(x=960, y=605, width=80, height=34), 1), (956, 601, 1040, 640))


if __name__ == "__main__":
    unittest.main()
