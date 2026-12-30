"""Small offline archives for visual_archive. No CLI, browser or compiler is run."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import visual_archive as archive


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")
    return digest(path)


class VisualArchiveTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.manifest = self.base / "manifest.json"
        self.groups = {}
        self.web = self.base / "frame.png"
        self.state = self.base / "state.json"
        Image.new("RGB", (20, 20), "white").save(self.web)
        save(self.state, {"frames": [digest(self.web)] * 5})

    def fixture(self, name, *, shots=True, failed=False, color="white", package="sample", source=None):
        folder = self.base / name
        folder.mkdir()
        scenario = folder / "job.json"
        matrix = folder / "matrix.json"
        trace = folder / ("trace.json" if source else "matrix.trace.json")
        entry = source or f"examples/{package}/src/App.rv"
        steps = [{"tree": True}]
        files, pairs = [scenario, matrix, trace], []
        if shots:
            frame = folder / "frame.png"
            Image.new("RGB", (20, 20), color).save(frame)
            steps.append({"screenshot": str(frame)})
            files.append(frame)
            pairs.append(dict(id=f"rufluent-{package}/frame.png", native=str(frame),
                              web=str(self.web), state=f"{self.state}#/frames", scale=1,
                              regions=[dict(name="core", box=[2, 2, 4, 4])]))
        save(scenario, steps)
        save(matrix, [dict(id="job", theme="light", scale=1, scenario=str(scenario))])
        result = dict(entry=entry, ok=True, engine="native", backend="ruvis", behavior="rust",
                      execution="rust-view", requiresVm=False,
                      steps=[dict(action=next(iter(a)), ok=True) for a in steps])
        save(trace, dict(ok=True, cases=[dict(id="job", exitCode=0, result=result)]))
        capture = dict(package="rufluent-" + package, cli="a" * 64, renderer="old/renderer",
                       hashes={p.name: digest(p) for p in files})
        if source:
            capture["source"] = dict(path=source, sha256="b" * 64)
        key = "frame" if package == "images" else "job"
        report = dict(cli=capture["cli"], cases={key: dict(steps=len(steps))},
                      issues=[[key, "edge"]] if failed else [])
        self.groups[name] = dict(folder=name, report=save(folder / "report.json", report),
                                 pairs=save(folder / "pairs.json", pairs),
                                 capture=save(folder / "capture.json", capture))
        save(self.manifest, dict(groups=self.groups))
        return folder

    def test_tooltip_app_requires_frame_keys_and_direction_requires_job_keys(self):
        app = self.fixture("hint", package="tooltips", source="examples/tooltips/src/App.rv")
        direction = self.fixture("rtl", package="tooltips", source="examples/tooltips/src/Direction.rv")

        def rename(folder, old, new):
            path = folder / "report.json"
            report = json.loads(path.read_bytes())
            report["cases"][new] = report["cases"].pop(old)
            self.groups[folder.name]["report"] = save(path, report)
            save(self.manifest, dict(groups=self.groups))

        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 2)
        rename(app, "job", "frame")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 0)
        rename(direction, "job", "frame")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 2)

    def test_direction_has_its_own_tree_steps_but_split_app_still_requires_attachments(self):
        self.fixture("flow", package="split-buttons", source="examples/split-buttons/src/Direction.rv")
        self.fixture("wrap", package="split-buttons", source="examples/split-buttons/src/Wrapping.rv")
        self.fixture("actions", package="split-buttons", source="examples/split-buttons/src/MessageActions.rv")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 0)
        self.fixture("missing", package="split-buttons")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 2)

    def test_icon_direction_uses_inline_trees_and_app_still_needs_attachments(self):
        self.fixture("direction", package="button-icons", source="examples/button-icons/src/Direction.rv")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 0)
        self.fixture("missing", package="button-icons")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 2)

    def test_menu_availability_needs_live_trees_and_app_still_needs_attachments(self):
        folder = self.fixture("live", package="menu-buttons", source="examples/menu-buttons/src/Availability.rv")
        trace = folder / "trace.json"
        data = json.loads(trace.read_bytes())
        capture = json.loads((folder / "capture.json").read_bytes())
        report = json.loads((folder / "report.json").read_bytes())
        tree = data["cases"][0]["result"]["steps"][0]
        for scale, elements in ((1, []), (2, [{"role": "Button"}])):
            tree.update(scale=scale, elements=elements)
            capture["hashes"][trace.name] = save(trace, data)
            with self.assertRaisesRegex(ValueError, "Missing menu button tree"):
                archive.verify_run(folder, capture, report)
        tree["scale"] = 1
        capture["hashes"][trace.name] = save(trace, data)
        archive.verify_run(folder, capture, report)
        self.groups["live"]["capture"] = save(folder / "capture.json", capture)
        self.fixture("keys", package="menu-buttons", source="examples/menu-buttons/src/Activation.rv")
        self.fixture("missing", package="menu-buttons")
        result = archive.audit(self.manifest)[0]
        self.assertIn("Missing menu button tree", result["invalid"]["keys"])
        self.assertEqual(set(result["invalid"]), {"missing", "keys"})

    def test_prefixed_pairs_and_zero_screenshot_group(self):
        self.fixture("A")
        self.fixture("B")
        self.fixture("C", shots=False, failed=True)
        with patch.object(archive, "image_info", wraps=archive.image_info) as verify:
            report, pairs = archive.audit(self.manifest)
        self.assertEqual(verify.call_count, 3)  # Two native frames share one reference.
        self.assertEqual(report["exit"], 1)
        self.assertEqual(report["totals"]["zeroPairs"], 1)
        self.assertEqual(report["totals"]["passed"], 2)
        self.assertEqual([p["id"] for p in pairs], ["A/rufluent-sample/frame.png", "B/rufluent-sample/frame.png"])

    def test_native_contract_failures_count_once_per_group(self):
        for browser, native in ((0, 0), (0, 1), (1, 0), (1, 1)):
            name = f"status-{browser}-{native}"
            folder = self.fixture(name, failed=bool(browser), shots=False, package="comboboxes",
                                  source="examples/comboboxes/tests/CompositionPrevent.rv")
            path = folder / "report.json"
            report = json.loads(path.read_bytes())
            report["nativeIssues"] = [["job", [["event counts by step"]]]] if native else []
            self.groups[name]["report"] = save(path, report)
            save(self.manifest, dict(groups={name: self.groups[name]}))
            result = self.pixels(browser or native)
            self.assertEqual(result["groups"][name]["nativeIssues"], native)
        self.fixture("old-format", shots=False)
        totals = self.pixels(1)["totals"]
        self.assertEqual((totals["issues"], totals["nativeIssues"]), (2, 2))
        self.assertEqual((totals["passed"], totals["failed"]), (2, 3))

    def test_missing_or_invalid_native_contract_results_invalidate_the_archive(self):
        folder = self.fixture("ime", shots=False, package="comboboxes",
                              source="examples/comboboxes/tests/CompositionPrevent.rv")
        path = folder / "report.json"
        report = json.loads(path.read_bytes())
        self.assertIn("Missing native contract", self.pixels(2)["invalid"]["ime"])
        for issues in (None, {}, "lost", [[]], ["job"], [["other", ["failure"]]]):
            with self.subTest(issues=issues):
                self.groups["ime"]["report"] = save(path, dict(report, nativeIssues=issues))
                save(self.manifest, dict(groups=self.groups))
                self.assertIn("Invalid report issue", self.pixels(2)["invalid"]["ime"])

    def test_reject_changed_files_without_losing_unrelated_groups(self):
        self.fixture("good")
        for index, filename in enumerate(("matrix.json", "job.json", "matrix.trace.json", "frame.png",
                                          "report.json", "pairs.json", "capture.json")):
            folder = self.fixture(str(index))
            with (folder / filename).open("ab") as file:
                file.write(b" ")
        report, pairs = archive.audit(self.manifest)
        self.assertEqual(report["exit"], 2)
        self.assertEqual(len(report["invalid"]), 7)
        self.assertEqual(list(report["groups"]), ["good"])
        self.assertEqual(len(pairs), 1)

    def test_reject_inconsistent_but_rehashed_results(self):
        for i, change in enumerate((
            lambda c: c.update(id="other"),
            lambda c: c["result"].update(entry="examples/other/src/App.rv"),
            lambda c: c["result"].update(requiresVm=True),
            lambda c: c["result"]["steps"].reverse(),
            lambda c: c["result"]["steps"][0].update(ok=False),
        )):
            folder = self.fixture(str(i))
            path = folder / "matrix.trace.json"
            data = json.loads(path.read_bytes())
            change(data["cases"][0])
            capture = json.loads((folder / "capture.json").read_bytes())
            capture["hashes"][path.name] = save(path, data)
            self.groups[str(i)]["capture"] = save(folder / "capture.json", capture)
        save(self.manifest, dict(groups=self.groups))
        report, pairs = archive.audit(self.manifest)
        self.assertEqual(set(report["invalid"]), set(self.groups))
        self.assertEqual(pairs, [])

    def test_reject_same_path_even_for_identical_images(self):
        path = self.fixture("alias") / "pairs.json"
        pairs = json.loads(path.read_bytes())
        pairs[0]["web"] = pairs[0]["native"]
        self.groups["alias"]["pairs"] = save(path, pairs)
        save(self.manifest, dict(groups=self.groups))
        self.assertIn("alias", archive.audit(self.manifest)[0]["invalid"])

    def test_browser_hashes_reloaded_between_audits(self):
        self.fixture("sample")
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 0)
        save(self.state, {"frames": [digest(self.web)] * 4})
        self.assertEqual(archive.audit(self.manifest)[0]["exit"], 2)

    def pixels(self, code):
        output = io.StringIO()
        with (contextlib.chdir(self.base), contextlib.redirect_stdout(output),
              patch.object(sys, "argv", ["visual_archive", str(self.manifest), "--pixels"])):
            self.assertEqual(archive.main(), code)
        out = Path(output.getvalue().splitlines()[0])
        return json.loads((out / "report.json").read_bytes())

    def test_pixels_and_evidence_error_precedence(self):
        self.fixture("empty", shots=False)
        self.assertNotIn("pixelSummary", self.pixels(0))
        self.fixture("images", package="images")
        self.assertEqual(self.pixels(0)["pixelSummary"]["identical"], 1)
        self.fixture("different", color="black")
        self.assertEqual(self.pixels(1)["pixelSummary"]["flaggedRegions"], 1)
        (self.fixture("lost") / "job.json").unlink()
        self.assertEqual(self.pixels(2)["pixelSummary"]["compared"], 2)


if __name__ == "__main__":
    unittest.main()
