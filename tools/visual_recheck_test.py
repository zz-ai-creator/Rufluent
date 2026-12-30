"""Tests for the saved-matrix batch runner. No browser or binary is needed."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import visual_recheck as review
from visual_matrix import VisualMatrix
from visual_matrix_test import stub_host


class BatchReview(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        folder = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name).resolve()
        self.native = self.work / "original"
        self.native.mkdir()
        self.cli = self.work / "fake-cli"
        self.cli.write_bytes(b"identity only")
        self.report = dict(cli=review.digest(self.cli), cases={"light-1": {}}, issues=[])
        (self.native / "capture.json").write_text("{}")
        (self.native / "pairs.json").write_text('[{"regions": [{}]}]')

    def evaluate(self, status=0, changes=None, corrupt=False):
        (self.native / "report.json").write_text(json.dumps(self.report))
        out = self.work / "rescored"
        out.mkdir()
        result = dict(self.report, rechecked=str(self.native))
        result.update(changes or {})
        (out / "report.json").write_text(json.dumps(result))
        (out / "pairs.json").write_bytes((self.native / "pairs.json").read_bytes())
        if corrupt:
            (out / "pairs.json").write_text("[]")
        proc = subprocess.CompletedProcess([], status, (str(out) + "\n").encode(), b"")
        with patch.object(review.subprocess, "run", return_value=proc) as run:
            row = review.check(("radios", self.work, self.native), self.cli, self.work, self.work / "logs")
        command = run.call_args.args[0]
        self.assertEqual(command[2].name, "checkboxes.py")
        self.assertEqual(command[3], "--radio")
        self.assertEqual(command[-2:], ["--recheck", self.native])
        return row

    def test_tag_picker_recovers_shared_host_order_and_rejects_invalid_combinations(self):
        pairs = self.native / "pairs.json"
        roots = [self.work / "first", self.work / "second"]
        scenarios = ["press", "editing"]
        rows = [dict(id=f"rufluent-tag-picker/{name}/shot.png", web=str(root / "shot.png"))
                for name, root in zip(scenarios, roots)]
        pairs.write_text(json.dumps(rows))
        for name in ("tags", "button", "locked"):
            self.assertEqual(review.tag_picker_options(name, roots[0], pairs), ["--" + name])
        self.assertEqual(review.tag_picker_options(scenarios, roots[0], pairs),
                         ["--press", "--include", "editing", roots[1]])
        for bad in ([], ["tags"], scenarios[::-1], ["press", "press"], ["press", "button"],
                    ["locked", "editing"], ["press", "--recheck"]):
            with self.assertRaises(ValueError):
                review.tag_picker_options(bad, roots[0], pairs)
        with self.assertRaises(ValueError):
            review.tag_picker_options(scenarios, roots[1], pairs)
        pairs.write_text(json.dumps([*rows, dict(rows[1], web=rows[0]["web"])]))
        with self.assertRaises(ValueError):
            review.tag_picker_options(scenarios, roots[0], pairs)

    def test_comboboxes_replay_two_shared_scenarios_and_a_separate_freeform_host(self):
        pairs = self.native / "pairs.json"
        shared = {"default", "editing"}

        def options(*names):
            rows = [dict(id=f"rufluent-comboboxes/{name}/frame.png",
                         web=str(self.work / name / "frame.png")) for name in names]
            pairs.write_text(json.dumps(rows))
            return review.host_options("rufluent-comboboxes", self.work / names[0], pairs, shared)

        self.assertEqual(options("default"), [])
        self.assertEqual(options("editing"), ["--editing"])
        self.assertEqual(options("freeform"), ["--freeform"])
        self.assertEqual(options("default", "editing"), ["--include", "editing", self.work / "editing"])
        self.assertEqual(options("editing", "default"), ["--editing", "--include", "default", self.work / "default"])
        for names in (("editing", "freeform"), ("freeform", "default"), ("--include",)):
            with self.assertRaises(ValueError):
                options(*names)

    def test_native_differences_remain_failures(self):
        self.report["nativeIssues"] = [["unexpected event"]]
        row = self.evaluate(status=1)
        self.assertEqual((row["exit"], row["issues"], row["nativeIssues"]), (1, 0, 1))

    def test_receipt_pins_original_files_even_on_differences(self):
        self.report["issues"] = [["light-1", "focus"]]
        row = self.evaluate(status=1)
        self.assertEqual(row["exit"], 1)
        self.assertEqual(row["archive"], {
            name: review.digest(self.native / f"{name}.json")
            for name in ("report", "capture", "pairs")
        })

    def test_changed_region_map_is_invalid(self):
        self.assertEqual(self.evaluate(corrupt=True)["exit"], 2)

    def test_changed_report_cannot_pass(self):
        self.assertEqual(self.evaluate(changes={"cases": {}})["exit"], 2)

    def test_deduplicate_and_keep_groups_in_order(self):
        out = self.work / "combined"
        out.mkdir()
        args = [str(self.cli), str(self.work), "--jobs", "2"]
        for name in ("images", "sliders", "images"):
            args += ["--recheck", name, "web", str(self.native)]
        def fake(job, *_):
            return dict(suite=job[0], exit=2 if job[0] == "images" else 0)
        with patch.object(review.tempfile, "mkdtemp", return_value=out), \
             patch.object(review, "check", side_effect=fake) as scorer, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review.main(args), 2)
        self.assertEqual(scorer.call_count, 2)
        self.assertFalse((out / "archive.json").exists())
        self.assertEqual([g["suite"] for g in review.read(out / "groups.json")["groups"]], ["images", "sliders"])


class ArchivedReview(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.enterContext(contextlib.chdir(self.work))
        Path("target/rust").mkdir(parents=True)

    def sample(self, name, mismatch=False):
        """Two historical inputs may have different source bytes and CLI identities."""
        base = self.work / name
        web = base / "web"
        web.mkdir(parents=True)
        cli = base / "identity"
        cli.write_text(name)
        entry = Path("examples/spins/src/Precision.rv")
        jsx = base / "tools/reference/spin_precision.jsx"
        for path in (base / entry, jsx, web / "source.jsx"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name)
        actions, steps, rows = [], [], []
        for label in ("Auto", "Mantissa", "Boundary", "Small", "Negative", "Huge", "Normal"):
            for action in ({"focus": label}, {"key": "ArrowUp"}, {"key": "ArrowDown"}):
                actions.extend([action, {"advanceMs": 32}, {"inspect": {"role": "SpinButton", "label": label}}])
                steps.extend(dict(ok=True, action=next(iter(a))) for a in actions[-3:])
                steps[-1]["semantics"] = dict(name=label, value="1", valueNow=1, focused=True)
                rows.append(list(steps[-1]["semantics"].values()))
        with contextlib.chdir(base), contextlib.redirect_stdout(io.StringIO()):
            Path("target/rust").mkdir(parents=True)
            host = stub_host(self, base)
            matrix = VisualMatrix("spins", [str(cli), "git", str(web)])
            states = {}
            cases = []
            for theme in ("light", "dark"):
                for scale in (1, 2):
                    key = f"{theme}-{scale}"
                    matrix.add(key, theme, scale, actions, "reduce")
                    matrix.report["cases"][key] = rows
                    states[key] = [list(row) for row in rows]
                    cases.append(dict(id=key, exitCode=0, result=dict(host, steps=steps, behavior="rust", requiresVm=False)))
            if mismatch:
                states["light-1"][0][-1] = False
                matrix.report["issues"].append(["light-1", 0, "Auto", "focused", True, False])
            doc = web / "reference.json"
            doc.write_text(json.dumps(dict(version="9.75.0", browser="159.0", states=states)))
            matrix.report["reference"] = review.digest(doc)
            proc = subprocess.CompletedProcess([], 0, json.dumps(dict(ok=True, cases=cases)).encode(), b"")
            with patch.object(subprocess, "run", return_value=proc):
                matrix.run(source=entry)
            matrix.finish()
        return dict(suite="spin_precision", cwd=name, cli=str(cli), renderer="git", reference=str(web),
                    native=str(matrix.out), **{k: review.digest(matrix.out / (k + ".json")) for k in review.METADATA})

    def run_groups(self, groups):
        manifest = self.work / "test.json"
        manifest.write_text(json.dumps(dict(groups=groups)), encoding="utf8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = review.main(["--manifest", str(manifest), "--sha256", review.digest(manifest), "--jobs", "1"])
        folder = Path(out.getvalue().splitlines()[0])
        result = review.read(folder / "groups.json")
        self.assertEqual(code, result["exit"])
        self.assertEqual((folder / "archive.json").exists(), code != 2)
        return result["groups"]

    def test_separate_checkouts_with_real_scorer_and_no_import_from_input(self):
        a, b = self.sample("old"), self.sample("new", mismatch=True)
        marker = self.work / "loaded"
        for file in ("sitecustomize.py", "visual_matrix.py", "tools/spin_precision.py"):
            (self.work / "old" / file).write_text(f"open({str(marker)!r}, 'w').close()")
        with patch.dict(os.environ, PYTHONPATH=str(self.work / "old")):
            rows = self.run_groups({"../not-a-path": a, "updated": b})
        self.assertFalse(marker.exists())
        self.assertEqual([r["exit"] for r in rows], [0, 1], rows)
        self.assertNotEqual(rows[0]["fixtures"], rows[1]["fixtures"])
        self.assertNotEqual(rows[0]["cliSha256"], rows[1]["cliSha256"])
        self.assertTrue(all(Path(r["output"]).parent == Path(r["logs"]) / "target/rust" for r in rows))
        self.assertEqual(rows[1]["issues"], 1)

    def test_identical_specs_reuse_the_score_but_different_hashes_are_checked(self):
        spec = self.sample("input")
        groups = {"first": spec, "other": dict(reversed(list(spec.items()))),
                  "changed": dict(spec, capture="0" * 64)}
        with patch.object(review, "archived", wraps=review.archived) as score:
            rows = self.run_groups(groups)
        self.assertEqual(score.call_count, 2)
        self.assertEqual([r["id"] for r in rows], list(groups))
        self.assertEqual([r["exit"] for r in rows], [0, 0, 2])
        self.assertEqual(rows[1]["reusedFrom"], "first")
        self.assertEqual(rows[1]["output"], rows[0]["output"])

    def test_several_manifests_keep_their_relative_paths_and_repeat(self):
        paths = []
        for name in ("a", "b"):
            spec = self.sample(name)
            spec["cwd"] = "."
            path = self.work / name / "saved.json"
            path.write_text(json.dumps({"groups": {"same": spec}}))
            paths.append(path)
        def invoke(manifests):
            args = [str(v) for m in manifests for v in ("--manifest", m, "--sha256", review.digest(m))]
            with contextlib.redirect_stdout(io.StringIO()) as log:
                self.assertEqual(review.main(args), 0)
            return Path(log.getvalue().splitlines()[0])
        first = invoke(paths)
        self.assertEqual(review.read(first / "groups.json")["scored"], 2)
        saved = first / "replay.json"
        self.assertEqual([v["cwd"] for v in review.read(saved)["groups"].values()],
                         [str(p.parent) for p in paths])
        repeat = invoke([saved])
        self.assertEqual(review.read(repeat / "archive.json"), review.read(first / "archive.json"))

    def test_untrusted_paths_and_wrong_pins_do_not_launch(self):
        spec = self.sample("old")
        bad = dict(spec, suite="../old/tools/spin_precision")
        changed = dict(spec, pairs="0" * 64)
        (self.work / "old/examples/spins/src/Precision.rv").write_text("replacement")
        with patch.object(subprocess, "run") as run:
            rows = self.run_groups({"unknown": bad, "pins": changed, "source": spec})
            run.assert_not_called()
        self.assertEqual([r["exit"] for r in rows], [2, 2, 2])
        self.assertIn("source changed", rows[-1]["error"])

    def test_original_trace_and_issues_are_rechecked(self):
        a, b = self.sample("one"), self.sample("two", mismatch=True)
        (Path(a["native"]) / "trace.json").write_text("{}")
        report = Path(b["native"]) / "report.json"
        report.write_text(json.dumps(dict(review.read(report), issues=[])))
        b["report"] = review.digest(report)
        rows = self.run_groups({"trace": a, "erased": b})
        self.assertEqual([r["exit"] for r in rows], [2, 2])
        self.assertIn("Unverified or historical Ruvis capture", rows[0]["error"])
        self.assertIn("rescored report differs", rows[1]["error"])

    def test_output_cannot_be_borrowed_from_another_group(self):
        spec = self.sample("old")
        proc = subprocess.CompletedProcess([], 0, (str(self.work) + "\n").encode(), b"")
        with patch.object(subprocess, "run", return_value=proc):
            rows = self.run_groups({"escape": spec})
        self.assertEqual(rows[0]["exit"], 2)
        self.assertIn("Unexpected report directory", rows[0]["error"])


if __name__ == "__main__":
    unittest.main()
