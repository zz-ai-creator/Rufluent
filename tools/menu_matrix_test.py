"""Verify menu matrix reuse without compiling an application."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from overlay_history import read_profiles
from menu_matrix import capture, capture_tree, fixture_file, scenario_file, selection_history
from visual_matrix_test import stub_host


class MenuMatrixTest(unittest.TestCase):
    def test_switch_events_keep_empty_selections_and_repeated_values(self):
        self.assertEqual(selection_history([]), {"assertEvents": []})
        self.assertEqual(selection_history(["extras=;", "extras=icons,tags;", "extras=icons,tags;"]), {
            "assertEvents": [
                {"name": "checkedValueChange", "args": ["extras", []]},
                {"name": "checkedValueChange", "args": ["extras", ["icons", "tags"]]},
                {"name": "checkedValueChange", "args": ["extras", ["icons", "tags"]]},
            ]
        })
        for bad in ["extras", "extras=tags", "=tags;", "extras=tags,;", "extras=tags;layout=list;"]:
            with self.assertRaises(ValueError):
                selection_history([bad])

    def setUp(self):
        base = Path("target/rust")
        base.mkdir(parents=True, exist_ok=True)
        tmp = TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.out = self.folder / "review"
        self.out.mkdir()
        self.cli = self.folder / "cli"
        self.cli.write_bytes(b"test")
        self.actions = [{"screenshot": str(self.folder / "panel.png")}]
        self.path = scenario_file(self.folder, self.folder, "light", self.actions)
        self.jobs = [dict(id="light", theme="light", scale=1, scenario=self.path)]
        self.result = {**stub_host(self, self.folder), "behavior": "rust", "requiresVm": False,
                       "steps": [{"ok": True, "action": "screenshot"}]}
        self.envelope = {"ok": True, "cases": [{"id": "light", "exitCode": 0, "result": self.result}]}
        self.runner = patch("menu_matrix.subprocess.run")
        self.run_process = self.runner.start()
        self.addCleanup(self.runner.stop)

    def replay(self, out):
        return capture(self.cli, Path("git"), ["rufluent-menus"], self.jobs, self.folder, out)

    def record(self):
        (self.folder / "panel.png").write_bytes(b"first")
        self.run_process.return_value = subprocess.CompletedProcess(
            [], 0, json.dumps(self.envelope).encode(), b"")
        return self.replay(self.folder)

    def test_recheck_does_not_launch_or_rewrite(self):
        expected = self.record()
        self.assertEqual(self.replay(self.out), expected)
        self.run_process.assert_called_once()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_supplemental_tree_uses_git_and_requires_a_matching_host(self):
        args = (self.cli, Path("git"), "ItemNames", self.folder / "item-names.json")
        tree = dict(self.result, elements=[])
        self.run_process.return_value = subprocess.CompletedProcess([], 0, json.dumps(tree).encode(), b"")
        self.assertEqual(capture_tree(*args, recheck=False), tree)
        self.assertNotIn("--ruvis-path", self.run_process.call_args.args[0])
        self.assertNotIn("RUVIS_PATH", self.run_process.call_args.kwargs["env"])
        self.assertEqual(capture_tree(*args, recheck=True), tree)
        args[-1].write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "historical Ruvis capture"):
            capture_tree(*args, recheck=True)
        self.run_process.assert_called_once()

    def test_reject_modified_files_and_profile(self):
        self.record()
        for name in ("panel.png", "light.json", "matrix.trace.json", "cli"):
            f = self.folder / name
            data = f.read_bytes()
            with self.subTest(name=name):
                f.write_bytes(data + b" ")
                reason = "historical Ruvis capture" if name == "matrix.trace.json" else "identity"
                with self.assertRaisesRegex(ValueError, reason):
                    self.replay(self.out)
                f.write_bytes(data)
        self.jobs[0]["scale"] = 2
        with self.assertRaisesRegex(ValueError, "Profile"):
            self.replay(self.out)
        self.run_process.assert_called_once()

    def test_reject_changed_scenario_without_modifying_it(self):
        with self.assertRaisesRegex(ValueError, "Scenario"):
            scenario_file(self.folder, self.out, "light", [{"key": "Tab"}])
        self.assertEqual(json.loads(Path(self.path).read_bytes()), self.actions)
        self.run_process.assert_not_called()

    def test_shared_fixture_across_checkouts(self):
        first = self.folder / "first/examples/menus/sub-trigger.json"
        second = self.folder / "second/examples/menus/sub-trigger.json"
        for source in (first, second):
            source.parent.mkdir(parents=True)
            source.write_text("[]")
        saved = fixture_file(self.folder, self.folder, first)
        self.assertEqual(saved.parent, self.folder)
        matrix = self.folder / "matrix-sub-trigger.json"
        matrix.write_text(json.dumps([{"scenario": str(saved)}]))
        first.unlink()
        self.assertEqual(fixture_file(self.folder, self.out, second), saved)
        second.write_text("[ ]")
        with self.assertRaisesRegex(ValueError, "Fixture changed"):
            fixture_file(self.folder, self.out, second)
        self.run_process.assert_not_called()

    def test_legacy_fixture_requires_identical_original(self):
        first = self.folder / "first/examples/menus/controlled.json"
        first.parent.mkdir(parents=True)
        second = self.out / "controlled.json"
        for source in (first, second):
            source.write_text("[]")
        matrix = self.folder / "matrix-controlled.json"
        matrix.write_text(json.dumps([{"scenario": str(first)}]))
        self.assertEqual(fixture_file(self.folder, self.out, second), first)
        first.write_text("[ ]")
        with self.assertRaisesRegex(ValueError, "Fixture changed"):
            fixture_file(self.folder, self.out, second)
        self.run_process.assert_not_called()

    def test_reject_wrong_action(self):
        self.result["steps"][0]["action"] = "click"
        with self.assertRaisesRegex(ValueError, "Unexpected step"):
            self.record()
        self.assertFalse((self.folder / "capture.json").exists())

    def test_reject_duplicate_image(self):
        self.jobs.append(dict(self.jobs[0], id="dark", theme="dark"))
        self.envelope["cases"].append(dict(self.envelope["cases"][0], id="dark"))
        with self.assertRaisesRegex(ValueError, "Duplicate capture"):
            self.record()

    def legacy_overlay(self, entry):
        (self.folder / "panel.png").write_bytes(b"panel")
        (self.folder / "report.json").write_text(json.dumps({"cli": "historical"}))
        result = dict(self.result, entry=entry, engine="native")
        (self.folder / "light.trace.json").write_text(json.dumps(result))
        fixture = ["rufluent-dialogs", "examples/dialogs/src/Alert.rv"]
        return read_profiles(self.folder, self.out, fixture, self.jobs)

    def test_legacy_overlay_accepts_relative_and_absolute_entries(self):
        entry = Path("examples/dialogs/src/Alert.rv")
        for path in (entry, self.folder / entry):
            with self.subTest(path=path):
                steps = self.legacy_overlay(str(path))
                self.assertEqual(steps["light"], self.result["steps"])
                receipt = json.loads((self.out / "legacy.json").read_bytes())
                self.assertEqual(receipt["originalCli"], "historical")
                self.assertFalse(receipt["recordedHostsVerified"])
        self.run_process.assert_not_called()

    def test_legacy_overlay_rejects_wrong_entry_or_extra_frame(self):
        for name in ("examples/dialogs/src/App.rv", "other/../examples/dialogs/src/Alert.rv"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Wrong fixture"):
                self.legacy_overlay(str(self.folder / name))
        (self.folder / "extra.png").write_bytes(b"unaccounted")
        with self.assertRaisesRegex(ValueError, "inventory"):
            self.legacy_overlay("examples/dialogs/src/Alert.rv")
        self.assertFalse((self.out / "legacy.json").exists())
        self.run_process.assert_not_called()


if __name__ == "__main__":
    unittest.main()
