"""Test the offline batch driver with temporary unit fixtures and no native process."""
from contextlib import chdir, redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import spin_bindings as suite
import ruvis_pin
from visual_matrix_test import stub_host


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf8")


class BatchTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir="target/rust")
        self.addCleanup(directory.cleanup)
        self.enterContext(chdir(Path(directory.name).resolve()))
        Path("target/rust").mkdir(parents=True)
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(redirect_stderr(StringIO()))
        self.process = self.enterContext(patch("subprocess.run", side_effect=AssertionError("Unexpected process")))
        self.addCleanup(self.process.assert_not_called)
        Path("tool").write_bytes(b"unit fixture")
        Path("renderer").mkdir()
        self.argv = ["tool", "renderer", "web"]
        Path("web").mkdir()
        Path("web/source.cjs").write_bytes(b"test")
        Path("web/reference.json").write_bytes(b"{}")
        for name in ["old", "new"]:
            folder = Path(name)
            folder.mkdir()
            for kind in ("bindings", "precision"):
                root = folder / kind
                root.mkdir()
                write(root / "capture.json", dict(cli=suite.digest(Path("tool")), renderer="renderer",
                                                 source={"path":kind + ".rv", "sha256":"test"}))
                write(root / "report.json", dict(cli=suite.digest(Path("tool")), cases={"unit":[1]},
                                                reference="test", issues=[["unit", 1]] if name == "old" else []))
        self.original_bindings = suite.bindings
        self.enterContext(patch.object(suite, "bindings", side_effect=self.score))

    @staticmethod
    def score(matrix, release):
        # Only the dispatch and aggregation paths are under test in this stub.
        assert matrix.args.recheck and matrix.root == matrix.args.recheck.resolve()
        original = json.loads((matrix.root / "report.json").read_bytes())
        original["rechecked"] = str(matrix.root)
        original["cases"] = {"unit":[1]}
        write(matrix.out / "report.json", original)
        return int(bool(original["issues"]))

    def replay(self, *options):
        return suite.main([*self.argv, *options])

    def summary(self):
        path, = Path("target/rust").glob("spin-bindings-*/batch.json")
        return json.loads(path.read_bytes())

    def test_single_recheck_legacy_form(self):
        self.assertEqual(self.replay("--recheck", "new/bindings"), 0)
        self.assertEqual(len(self.summary()["groups"]), 1)

    def test_repeated_recheck_retains_earlier_failures(self):
        self.assertEqual(self.replay("--recheck", "old/bindings", "--recheck", "new/bindings"), 1)
        report = self.summary()
        self.assertEqual(report["code"], 1)
        self.assertEqual([item["bindings"]["issues"] for item in report["groups"]], [1, 0])

    def test_recheck_pair_uses_precision_offline(self):
        args = ["--precision-reference", "web"]
        Path("web/source.jsx").write_bytes(b"unit")
        for name in ("old", "new"):
            args.extend(["--recheck", name + "/bindings", "--precision-recheck", name + "/precision"])

        def precision():
            import sys
            root = Path(sys.argv[sys.argv.index("--recheck") + 1])
            out = Path(tempfile.mkdtemp(dir="target/rust")).resolve()
            print(out)
            return self.score(SimpleNamespace(args=SimpleNamespace(recheck=root), root=root, out=out), False)
        with patch("spin_precision.main", side_effect=precision):
            self.assertEqual(self.replay(*args), 1)
        self.assertEqual([r["precision"]["issues"] for r in self.summary()["groups"]], [1, 0])

    def test_invalid_capture_never_builds(self):
        root = Path("new/bindings").resolve()
        rows, steps = suite.plan()
        write(root / "report.json", dict(reference=suite.digest(Path("web/reference.json")),
                                         plan=rows, execution="rust-view"))
        matrix = []
        for theme, scale in suite.PROFILES:
            key = f"{theme}-{scale}"
            scenario = root / (key + ".json")
            write(scenario, steps)
            matrix.append(dict(id=key, theme=theme, scale=scale, scenario=str(scenario), motion="reduce"))
        write(root / "matrix.json", matrix)
        host = stub_host(self, root)
        trace = dict(ok=True, cases=[dict(id=job["id"], exitCode=0, result=host) for job in matrix])
        write(root / "trace.json", trace)
        ruvis_pin.record_hosts(trace, "git", ruvis_pin.environment("git"),
                               root / "ruvis-pin.json", root / "trace.json")
        suite.SOURCE.parent.mkdir(parents=True)
        suite.SOURCE.write_bytes(b"unit")
        with patch.object(suite, "bindings", self.original_bindings), patch.object(suite, "reference", return_value={}):
            with self.assertRaisesRegex(ValueError, "Capture or tool identity changed"):
                self.replay("--recheck", str(root))
            write(root / "light-1.json", steps[:-1])
            with self.assertRaisesRegex(ValueError, "Scenario changed"):
                self.replay("--recheck", str(root))

    def test_duplicate_capture_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.replay("--recheck", "old/bindings", "--recheck", "new/../old/bindings")

    def test_changed_result_rejected(self):
        p = Path("old/bindings/report.json")
        altered = json.loads(p.read_bytes())
        altered["cases"] = {}
        write(p, altered)
        with self.assertRaisesRegex(ValueError, "differs"):
            self.replay("--recheck", "old/bindings")

    def test_unpaired_or_mixed_workspace_rejected(self):
        pair = ["--recheck", "old/bindings", "--precision-reference", "web",
                "--precision-recheck", "new/precision"]
        with self.assertRaisesRegex(ValueError, "same workspace"):
            self.replay(*pair)
        for extra in (["--recheck", "new/bindings"], ["--release"]):
            with self.assertRaisesRegex(ValueError, "development"):
                self.replay(*pair, *extra)

    def test_precision_or_incomplete_option_cannot_start_live_run(self):
        for extra in (["--recheck"], ["--precision-recheck", "old/precision"],
                      ["--precision-reference", "web", "--precision-recheck", "old/precision"]):
            with self.assertRaises(SystemExit):
                self.replay(*extra)


if __name__ == "__main__":
    unittest.main()
