"""Check matrix reuse and reject changed evidence without running a renderer."""
import json
import os

import ruvis_pin
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

from visual_matrix import VisualMatrix, static_template_order


class TemplateOrderTest(unittest.TestCase):
    def test_positioned_separator_follows_buttons_only_in_paint_order(self):
        painted = [{"template": 4, "role": "Toolbar"}, {"template": 9, "role": "Button"},
                   {"template": 6, "role": "Separator"}]
        self.assertEqual([n["role"] for n in static_template_order(painted)],
                         ["Toolbar", "Separator", "Button"])
        self.assertEqual(painted[-1]["role"], "Separator")

    def test_repeated_template_requires_instance_matching(self):
        with self.assertRaisesRegex(ValueError, "instance-aware"):
            static_template_order([{"template": 4}, {"template": 4}])

    def test_editor_columns_reject_slot_drift_before_comparing_roles(self):
        from editor_direction import editor_columns

        groups = [[{"name": "fui-Label"}] * 3 + [{"name": "fui-Input"}]] * 3
        roles = ([None] * 2 + ["Label", None, None] * 3 + [None, None, "SearchBox"]) * 3
        painted = [dict(template=i, role=role) for i, role in enumerate(roles)]
        columns = editor_columns(painted[::-1], groups)
        self.assertEqual([col[-1]["template"] for col in columns], [13, 27, 41])
        for i in range(3):
            with self.subTest(column=i):
                # Add one obsolete slot between the search field and the next wrapper.
                extra = dict(template=13.5 + i * 14, role=None)
                with self.assertRaisesRegex(ValueError, f"EditorColumn {i+1} .*expected 12 .*got 13"):
                    editor_columns(painted + [extra], groups)


def fixture_host(root, key="fixture"):
    root = root.resolve()
    exe = root / "cache" / ruvis_pin.REV / "hosts" / key / "app.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"fixture")
    manifest = root / "crates/ruvis/Cargo.toml"
    info = dict(revision=ruvis_pin.REV, executable=str(exe), checkout=str(root),
                ruvue=ruvis_pin.VUE_REV, snapshot=ruvis_pin.SNAPSHOT, icu="d" * 64,
                packages={"ruvis": dict(source=None, manifest=str(manifest))},
                sha256=ruvis_pin.digest(exe), lock="b" * 64, manifest="c" * 64)
    info["artifacts"] = dict(profile="dev", sha256=info["sha256"],
                             links={"ruvis": {}, "ruvue-runtime": {}})
    return info


def stub_host(case, root):
    """Stub Cargo's workspace and host inspection, keeping receipt creation and validation real."""
    info = fixture_host(root)
    case.enterContext(patch.dict(os.environ, RUVUE_CACHE_DIR=str(root.resolve() / "cache")))
    case.enterContext(patch.object(ruvis_pin, "check_renderer", return_value=info))
    case.enterContext(patch.object(ruvis_pin, "check_host", return_value=info))
    return dict(ok=True, cached=False, executable=info["executable"])


class MatrixTest(unittest.TestCase):
    def setUp(self):
        base = Path("target/rust")
        base.mkdir(exist_ok=True, parents=True)
        self.folder = Path(tempfile.mkdtemp(prefix="matrix-test-", dir=base))
        self.cli = self.folder / "cli"
        self.cli.write_bytes(b"stub")
        self.source = self.folder / "Empty.rv"
        self.source.write_bytes(b"empty")
        self.result = stub_host(self, self.folder)
        self.args = [str(self.cli), "git", str(self.folder)]
        self.start_capture()

    def start_capture(self, *options):
        self.capture = VisualMatrix("spins", [*self.args, *options], prefix="spin-empty")
        self.shot = self.capture.root / "light-1.png"
        self.shot.write_bytes(b"frame")
        self.steps = [{"tree": True}, {"screenshot": str(self.shot)}]
        self.capture.add("light-1", "light", 1, self.steps)

    def record(self, source=None, mutate=False, release=False):
        trace = {"ok": True, "cases": [{"id": "light-1", "exitCode": 0, "result": self.result}]}

        def execute(cmd, **kwargs):
            if mutate:
                self.source.write_bytes(b"different")
            return CompletedProcess(cmd, 0, json.dumps(trace).encode(), b"")

        with patch("visual_matrix.subprocess.run", side_effect=execute) as run:
            self.capture.run(source=source, release=release)
            self.assertEqual(run.call_count, 1)
            command = run.call_args.args[0]
            self.assertEqual(command.count("--release"), int(release))
            self.assertEqual(command[4:command.index("--engine")], [] if source is None else [source])

    def replay(self, source=None, scale=1, release=False, grid=None):
        options = ["--pixel-grid", grid] if grid else []
        matrix = VisualMatrix("spins", [*self.args, *options, "--recheck", str(self.capture.root)])
        with patch("visual_matrix.subprocess.run", side_effect=AssertionError("unexpected build")):
            matrix.add("light-1", "light", scale, self.steps)
            self.assertEqual(matrix.run(source=source, release=release), {"light-1": self.result})

    def test_release_identity(self):
        self.record(release=True)
        self.replay(release=True)
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.replay()

    def test_alternate_source(self):
        self.record(self.source)
        self.replay(self.source)
        self.source.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.replay(self.source)

    def test_mid_capture_edit(self):
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.record(self.source, mutate=True)
        self.assertFalse((self.capture.root / "capture.json").exists())

    def test_matrix_and_scenario(self):
        self.record()
        self.replay()
        with self.assertRaisesRegex(ValueError, "Variant"):
            self.replay(scale=2)
        self.steps.append({"key": "Tab"})
        with self.assertRaisesRegex(ValueError, "Scenario"):
            self.replay()

    def test_pixel_grid_is_part_of_matrix_identity(self):
        self.record()
        self.assertNotIn("pixelGrid", json.loads((self.capture.root / "matrix.json").read_bytes())[0])
        with self.assertRaisesRegex(ValueError, "Variant"):
            self.replay(grid="logical")
        for grid, other in (("logical", "device"), ("device", "logical")):
            self.start_capture("--pixel-grid=" + grid)
            self.record()
            self.assertEqual(json.loads((self.capture.root / "matrix.json").read_bytes())[0]["pixelGrid"], grid)
            self.replay(grid=grid)
            for mismatch in (None, other):
                with self.assertRaisesRegex(ValueError, "Variant"):
                    self.replay(grid=mismatch)

    def test_mismatched_revision_and_host_are_rejected(self):
        self.record()
        path = self.capture.root / "ruvis-pin.json"
        original = json.loads(path.read_bytes())
        for changes, reason in [({"revision": "0" * 40}, "historical"),
                                ({"hosts": {"other": {}}}, "Host set")]:
            path.write_text(json.dumps(dict(original, **changes)))
            with self.assertRaisesRegex(ValueError, reason):
                self.replay()

    def test_capture_requires_actual_links_and_matching_host_key(self):
        with patch.object(ruvis_pin, "check_host", wraps=ruvis_pin.check_host) as check:
            self.record()
            self.assertTrue(check.call_args.kwargs["links"])
        self.result["hostCache"] = dict(key="unrelated", profile="dev")
        with self.assertRaisesRegex(ValueError, "host key"):
            self.record()

    def test_mismatched_linked_binary_cannot_be_rescored(self):
        self.record()
        path = self.capture.root / "ruvis-pin.json"
        receipt = json.loads(path.read_bytes())
        info, = receipt["hosts"].values()
        info["artifacts"] = {"sha256": "0" * 64}
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "linked"):
            self.replay()
        del info["artifacts"]
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "linked"):
            self.replay()

    def test_capture_identity(self):
        self.record()
        for item in (self.cli, self.shot, self.capture.root / "matrix.trace.json"):
            with self.subTest(path=item):
                saved = item.read_bytes()
                item.write_bytes(saved + b" ")
                reason = "historical" if item.name == "matrix.trace.json" else "identity changed"
                with self.assertRaisesRegex(ValueError, reason):
                    self.replay()
                item.write_bytes(saved)


if __name__ == "__main__":
    unittest.main()
