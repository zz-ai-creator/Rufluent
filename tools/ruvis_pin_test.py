"""Exercise dependency checks without compiling a host."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ruvis_pin as pin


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
