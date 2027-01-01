"""Exercise dependency checks without compiling a host."""
import hashlib
import json
from pathlib import Path
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch

import ruvis_pin as pin
from visual_matrix_test import stub_host


class PreparationInputsTest(unittest.TestCase):
    def test_cargo_inputs_and_compiler_invalidate_partial_preparation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pin, "ROOT", Path(tmp)), \
                patch.object(pin, "WORKSPACE", {"members": ["crates/lib"]}):
            cli = pin.ROOT / "cli"
            paths = [cli, *(pin.ROOT / name for name in
                     ("Cargo.toml", "Cargo.lock", ".cargo/config.toml", "crates/lib/Cargo.toml"))]
            for path in paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"one")
            identity = pin.preparation_inputs(cli)
            for path in paths:
                path.write_bytes(b"two")
                self.assertNotEqual(identity, pin.preparation_inputs(cli))
                path.write_bytes(b"one")
            self.assertEqual(identity, pin.preparation_inputs(cli))


class MatrixCaptureTest(unittest.TestCase):
    def setUp(self):
        root = pin.ROOT / "target/rust"
        root.mkdir(exist_ok=True, parents=True)
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=root)))
        self.row = stub_host(self, self.base)
        self.matrix = self.base / "jobs.json"
        self.matrix.write_bytes(b'[{"id":"first"}]')
        self.trace = self.base / "suite.trace.json"
        self.receipt = self.trace.with_suffix(".pin.json")

    def capture(self, renderer, *, name="first", code=0):
        data = {"ok": not code, "cases": [{"id": name, "exitCode": code, "result": self.row}]}
        raw = json.dumps(data).encode()
        with patch("subprocess.run", return_value=CompletedProcess([], code, raw, b"diagnostics")) as run:
            pin.run_matrix("cli", renderer, "package", self.matrix, self.trace, "Entry.rv")
        self.assertEqual(self.trace.read_bytes(), raw)
        self.assertEqual(self.trace.with_suffix(".stderr.log").read_bytes(), b"diagnostics")
        return run.call_args

    def test_workspace_and_explicit_renderer(self):
        crate = pin.VUE / "vendor/ruvis/crates/ruvis"
        self.assertEqual(pin.renderer_path(Path("git")), crate)
        for renderer, extra in ((Path("git"), []), (crate, ["--ruvis-path", crate])):
            call = self.capture(renderer)
            self.assertEqual(call.args[0], ["cli", "test", "-p", "package", "Entry.rv",
                                            "--engine", "native", *extra, "--matrix", self.matrix, "--json"])
            self.assertEqual(Path(call.kwargs["env"]["RUVUE_CACHE_DIR"]).name, pin.REV)
            pin.check_record(self.receipt, self.trace)
            self.row["cached"] = True

    def test_failed_or_reordered_matrix_has_no_receipt(self):
        self.capture("git", code=1)
        self.assertFalse(self.receipt.exists())
        with self.assertRaisesRegex(ValueError, "Incomplete native matrix"):
            self.capture("git", name="other")
        self.assertFalse(self.receipt.exists())

    def test_unknown_cache_is_rejected(self):
        self.row["cached"] = True
        with self.assertRaisesRegex(ValueError, "Unverified cached host"):
            self.capture("git")

    def test_tree_and_scenario_bind_same_cached_host(self):
        for operation in ("tree", "test"):
            trace = self.base / f"{operation}.json"
            args = ["cli", operation, "Entry.rv"]
            if operation == "test":
                args.extend(["--scenario", "click.json"])
            raw = json.dumps(self.row).encode()
            with patch("subprocess.run", return_value=CompletedProcess([], 0, raw, b"")) as run:
                pin.run_native("git", trace, args)
            self.assertEqual(run.call_args.args[0], [*args, "--engine", "native", "--json"])
            pin.check_record(trace.with_suffix(".pin.json"), trace)
            self.row["cached"] = True

    def test_successful_process_cannot_certify_unsuccessful_or_mixed_results(self):
        case = dict(id="first", exitCode=0, result=self.row)
        for row, matrix in ((dict(self.row, ok=False), None),
                            (dict(ok=True, cases=[case]), None),
                            (dict(ok=True, cases=[dict(case, exitCode=1)]), self.matrix),
                            (dict(ok=True, cases=[dict(case, result=dict(self.row, ok=False))]), self.matrix)):
            raw = json.dumps(row).encode()
            with patch("subprocess.run", return_value=CompletedProcess([], 0, raw, b"")):
                with self.assertRaises(ValueError):
                    pin.run_native("git", self.trace, ["cli", "test"], matrix=matrix)
            self.assertEqual(self.trace.read_bytes(), raw)
            self.assertFalse(self.receipt.exists())

    def test_release_flag_survives_matrix_capture(self):
        with patch("subprocess.run", return_value=CompletedProcess([], 1, b"", b"")) as run:
            pin.run_matrix("cli", "git", "example", self.matrix, self.trace, "Entry.rv", release=True)
        self.assertEqual(run.call_args.args[0][-4:], ["--matrix", self.matrix, "--json", "--release"])


class BundledRendererTest(unittest.TestCase):
    def setUp(self):
        base = pin.ROOT / "target/rust"
        base.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.vue = Path(temp.name).resolve()
        self.repo = self.vue / "vendor/ruvis"
        self.enterContext(patch.object(pin, "VUE", self.vue))
        self.enterContext(patch.object(pin, "check_checkout", return_value={}))
        self.graph = {"workspace_members": ["app"], "packages": []}
        self.package("ruvue-" + "a" * 32, self.vue / "host", "app")
        self.package("ruvue-runtime", self.vue / "crates/ruvue-runtime")
        self.package("ruvis", self.repo / "crates/ruvis")
        self.package("ruvis-skia", self.repo / "crates/ruvis-skia")

    def package(self, name, root, ident=None):
        file = root / "Cargo.toml"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(name, encoding="utf-8")
        self.graph["packages"].append(dict(id=ident or name, name=name, source=None,
                                           manifest_path=str(file), version="0.0.0"))

    def test_pins_match_both_local_main_branches(self):
        with patch.object(pin, "run", side_effect=[pin.VUE_REV, pin.REV]) as git:
            self.assertEqual(pin.check_local_main(self.repo), {"ruvue": pin.VUE_REV, "ruvis": pin.REV})
            for call, repo in zip(git.call_args_list, (self.vue, self.repo), strict=True):
                self.assertEqual(call.args, ("git", "-C", repo, "rev-parse", "--verify", "refs/heads/main"))

    def test_reject_branch_drift_even_when_pinned_objects_exist(self):
        for name, revisions in (("ruvue", ["other"]), ("ruvis", [pin.VUE_REV, "other"])):
            with self.subTest(name=name), patch.object(pin, "run", side_effect=revisions):
                with self.assertRaisesRegex(ValueError, name + " local main"):
                    pin.check_local_main(self.repo)

    def test_generated_host(self):
        result = pin.resolved(self.graph)
        self.assertEqual(set(result["packages"]), {"ruvis", "ruvis-skia"})
        self.assertEqual(set(result["ruvue_manifests"]), {"ruvue-runtime"})

    def test_missing_runtime(self):
        self.graph["packages"].pop(1)
        with self.assertRaisesRegex(ValueError, "Missing Ruvue runtime"):
            pin.resolved(self.graph)

    def test_mixed_sources(self):
        renderer = self.graph["packages"][-1]
        renderer["source"] = "git+file:///elsewhere"
        with self.assertRaisesRegex(ValueError, "Cargo source"):
            pin.resolved(self.graph)
        renderer["source"] = None
        self.package("ruvis-surface-win", self.vue / "other/crates/ruvis-surface-win")
        with self.assertRaisesRegex(ValueError, "Mixed Ruvis"):
            pin.resolved(self.graph)

    def test_other_runtime_or_duplicate_renderer(self):
        self.package("ruvue-view", self.vue / "other/crates/ruvue-view")
        with self.assertRaisesRegex(ValueError, "Unexpected Ruvue"):
            pin.resolved(self.graph)
        self.graph["packages"].pop()
        self.package("ruvis", self.repo / "crates/ruvis")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            pin.resolved(self.graph)

    def test_inventory(self):
        (self.repo / "Cargo.toml").write_bytes(b"workspace")
        (self.repo / "vendor").mkdir()
        manifest = self.vue / "inventory"
        entries = {path.relative_to(self.repo).as_posix(): pin.digest(path)
                   for path in self.repo.rglob("Cargo.toml")}
        manifest.write_bytes("".join(f"{sha}  {name}\n" for name, sha in entries.items()).encode())
        sha = hashlib.sha256(manifest.read_bytes()).hexdigest()
        self.assertEqual(pin.verify_inventory(self.repo, manifest, sha), set(entries))
        with self.assertRaisesRegex(ValueError, "inventory SHA-256"):
            pin.verify_inventory(self.repo, manifest, "f" * 64)
        (self.repo / "Cargo.toml").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "contents"):
            pin.verify_inventory(self.repo, manifest, sha)
        (self.repo / "vendor/extra.rs").touch()
        with self.assertRaisesRegex(ValueError, "file set"):
            pin.verify_inventory(self.repo, manifest, sha)


if __name__ == "__main__":
    unittest.main()
