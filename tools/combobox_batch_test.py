"""Exercise batch partitioning and offline replay without starting a native host."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import combobox_batch as batch
from visual_matrix_test import stub_host


class BatchTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(exist_ok=True, parents=True)
        self.dir = Path(tempfile.mkdtemp(dir=root, prefix="batch-test-")).resolve()
        self.host = stub_host(self, self.dir)
        cli = self.dir / "cli"
        cli.write_bytes(b"fixture")
        self.args = ["batch", str(cli), str(self.dir), "--ime", *[str(self.dir)] * 4]

    @staticmethod
    def plan(ref, folder, **options):
        file = folder / "one.json"
        batch.write(file, [{"focus": "Colors"}])
        return [dict(id="one", scale=1, theme="light", scenario=str(file))], {}

    def capture(self, command, **kwargs):
        jobs = batch.read(command[command.index("--matrix") + 1])
        entry = str(command[command.index("--engine") - 1])
        assert len(jobs) == len({job["id"] for job in jobs}) == 3
        result = dict(self.host, entry=entry, engine="native", backend="ruvis", steps=[{"action": "focus"}])
        cases = [dict(id=job["id"], exitCode=0, result=result) for job in jobs]
        return subprocess.CompletedProcess(command, 0, json.dumps(dict(ok=True, cases=cases)).encode(), b"")

    def score(self, jobs, refs, data, cli_hash, **options):
        self.assertEqual([case["id"] for case in data["cases"]], ["one"])
        return dict(issues=[["one", "test"]] if options["edges"] else [])

    def execute(self, source=None):
        args = self.args if source is None else self.args + ["--recheck", str(source)]
        output = io.StringIO()
        with (patch.object(sys, "argv", args), patch.object(batch, "sources", return_value={}),
              patch.object(batch.ime, "plan", self.plan), patch.object(batch.ime, "score", self.score),
              patch.object(subprocess, "run", side_effect=self.capture) as run,
              contextlib.redirect_stdout(output)):
            try:
                code = batch.main()
            finally:
                if source is not None:
                    run.assert_not_called()
        if source is None:
            self.assertEqual(run.call_count, 2)
        path = Path(output.getvalue().splitlines()[0])
        return code, path, batch.read(path / "batch.json")

    def test_group_and_recheck(self):
        code, out, receipt = self.execute()
        self.assertEqual(code, 1)
        self.assertEqual(len(receipt["groups"]), 6)
        code, _, replay = self.execute(out)
        self.assertEqual(code, 1)
        self.assertEqual(replay["groups"], receipt["groups"])

    def test_empty_manifest_cannot_start_a_host(self):
        batch.write(self.dir / "batch.json", None)
        with self.assertRaises(ValueError):
            self.execute(self.dir)

    def test_one_invalid_host_does_not_hide_other_groups(self):
        _, out, receipt = self.execute()
        receipt["hosts"]["examples/comboboxes/src/App.rv"]["sha256"] = "0" * 64
        batch.write(out / "batch.json", receipt)
        code, _, replay = self.execute(out)
        self.assertEqual(code, 2)
        self.assertEqual(len(replay["incomplete"]), 1)
        self.assertEqual(set(replay["groups"]), {"detail", "replaceDetail", "detailEdges"})

    def test_old_complete_manifest_without_incomplete(self):
        _, out, saved = self.execute()
        del saved["incomplete"]
        batch.write(out / "batch.json", saved)
        code, _, replay = self.execute(out)
        self.assertEqual(code, 1)
        self.assertEqual(replay["groups"], saved["groups"])
        self.assertEqual(replay["incomplete"], {})

    def test_prior_failure_or_unexpected_group_stays_incomplete(self):
        _, out, saved = self.execute()
        for bad in (dict(saved, incomplete={"host": {"groups": ["ime"]}}),
                    dict(saved, groups=dict(saved["groups"], extra={}))):
            batch.write(out / "batch.json", bad)
            code, _, replay = self.execute(out)
            self.assertEqual(code, 2)
            self.assertTrue(replay["incomplete"])
            self.assertEqual(replay["groups"], saved["groups"])

    def test_missing_and_changed_summaries_and_reports(self):
        _, out, saved = self.execute()
        del saved["groups"]["ime"]
        saved["groups"]["replaceDetail"]["steps"] += 1
        batch.write(out / "batch.json", saved)
        missing = out / "detail/report.json"
        missing.unlink()
        changed = out / "imeEdges/report.json"
        report = batch.read(changed)
        report["issues"][0][1] = "different issue, same totals"
        batch.write(changed, report)
        code, _, replay = self.execute(out)
        self.assertEqual(code, 2)
        self.assertEqual(set(replay["incomplete"]), {"ime", "replaceDetail", "detail", "imeEdges"})
        self.assertEqual(set(replay["groups"]), {"replace", "detailEdges"})
        self.assertFalse(missing.exists())
        self.assertEqual(batch.read(changed), report)

    def test_invalid_host_count_or_missing_host(self):
        _, out, saved = self.execute()
        key = "examples/comboboxes/src/App.rv"
        saved["hosts"][key]["cases"] += 1
        for remove in (False, True):
            if remove:
                del saved["hosts"][key]
            batch.write(out / "batch.json", saved)
            code, _, replay = self.execute(out)
            self.assertEqual(code, 2)
            self.assertEqual(replay["incomplete"][key]["groups"], ["ime", "imeEdges", "replace"])
            self.assertEqual(set(replay["groups"]), {"detail", "replaceDetail", "detailEdges"})

    def test_reference_damage_is_local(self):
        _, out, saved = self.execute()
        del saved["references"]["ime"]
        batch.write(out / "batch.json", saved)
        code, _, replay = self.execute(out)
        self.assertEqual(code, 2)
        self.assertEqual(set(replay["incomplete"]), {"ime"})
        self.assertEqual(set(replay["groups"]), set(saved["groups"]) - {"ime"})


if __name__ == "__main__":
    unittest.main()
