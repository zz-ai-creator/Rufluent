"""Focused local tests of the development receipt and selection policy."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import dev


class Selection(unittest.TestCase):
    def setUp(self):
        self.packages = dict.fromkeys(["rufluent", "buttons", "badges"])
        self.before = {
            "cli": "1",
            "files": {"button.rv": "A", "theme.css": "X", "lib.rs": "R"},
        }
        self.old = dict(
            self.before,
            dependencies={
                "rufluent": ["button.rv", "theme.css"],
                "buttons": ["button.rv", "theme.css"],
                "badges": ["theme.css"],
            },
            outputs={key: ["valid"] for key in self.packages},
        )

    def choose(self, **files):
        current = dict(self.before, files=self.before["files"] | files)
        with patch.object(dev, "outputs", return_value=["valid"]):
            return dev.choose(self.old, current, self.packages)

    def test_verified_library_requires_closed_graph(self):
        pin = dev.pin
        kit = pin.ROOT / "crates/rufluent/Cargo.toml"
        dep = {"id": "dep", "metadata": {}}
        graph = {
            "workspace_members": ["kit"],
            "packages": [
                {
                    "id": "kit",
                    "name": "rufluent",
                    "version": "1",
                    "manifest_path": str(kit),
                },
                dep,
            ],
            "resolve": {"nodes": [{"id": "kit", "deps": [{"pkg": "dep"}]}]},
        }
        with (
            patch.object(pin, "metadata", return_value=graph),
            patch.object(pin, "check_checkout") as checked,
            patch.object(
                pin, "_sources", return_value=(pin.VUE / "vendor/ruvis", {}, {})
            ),
        ):
            proof = pin.verify_development("rufluent")
            self.assertEqual(proof["digest"], pin.digest(kit))
            checked.assert_called_once_with(pin.VUE / "vendor/ruvis")
            dep["metadata"]["ruvue"] = {}
            self.assertIsNone(pin.verify_development("rufluent"))
            with (
                patch.object(
                    pin, "manifests", side_effect=[{"lock": "1"}, {"lock": "2"}]
                ),
                self.assertRaisesRegex(ValueError, "Workspace changed"),
            ):
                pin.verify_development("rufluent")
            checked.side_effect = ValueError("dirty checkout")
            with self.assertRaisesRegex(ValueError, "dirty checkout"):
                pin.verify_development("rufluent")

    def test_local_edit_and_shared_input(self):
        self.assertEqual(self.choose(), [])
        self.assertEqual(self.choose(**{"button.rv": "B"}), ["rufluent", "buttons"])
        for name in ("theme.css", "lib.rs", "added.rv"):
            self.assertEqual(self.choose(**{name: "new"}), list(self.packages))

    def test_output_and_compiler_invalidation(self):
        self.old["outputs"]["badges"] = ["damaged"]
        self.assertEqual(self.choose(), ["badges"])
        self.old["cli"] = "2"
        self.assertEqual(self.choose(), list(self.packages))

    def test_rebind_requires_matching_contract_and_both_hosts(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "target/ruvue"
            folder.mkdir(parents=True)
            hosts = [folder / "dynamic.rs", folder / "static.rs"]
            previous = ("Button.rv", "shape", "old")
            index = {
                "getters": [("Button.rv", "shape", "new")],
                "ranges": {"new": [0, 1]},
            }
            code = b"const FACTORIES:x=&[::rufluent::views::old];"
            hosts[0].write_bytes(code)
            hosts[1].write_bytes(b"unknown")
            self.assertFalse(dev.rebind(previous, index, [base]))
            self.assertEqual(hosts[0].read_bytes(), code)
            hosts[1].write_bytes(code)
            self.assertFalse(dev.rebind(("Button.rv", "other", "old"), index, [base]))
            self.assertTrue(dev.rebind(previous, index, [base]))
            for host in hosts:
                self.assertEqual(host.read_bytes(), code.replace(b"old", b"new"))

    def test_projection_checks_source_and_preserves_static_dependencies(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "target/ruvue"
            folder.mkdir(parents=True)
            full = base / "ruvue-generated/views.rs"
            full.parent.mkdir()
            full.write_bytes(b"<ABC>")
            ids = ["__factory_" + c * 64 for c in "abc"]
            for name, key in zip(("dynamic.rs", "static.rs"), ids[::2], strict=True):
                (folder / name).write_text("::rufluent::views::" + key)
            index = {
                "ranges": {k: [i + 1, i + 2] for i, k in enumerate(ids)},
                "sha256": dev.pin.digest(full),
            }
            packages = {dev.KIT: base, "example": base}
            self.assertEqual(dev.project_views(packages, index), 2)
            self.assertEqual((folder / "selected.rs").read_bytes(), b"<AC>")
            full.write_bytes(b"<XXX>")
            with self.assertRaises(RuntimeError):
                dev.project_views(packages, index)

    def test_stable_host_binding_and_fallback(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "target/ruvue/dynamic.rs"
            source.parent.mkdir(parents=True)
            code = (
                "#[allow(dead_code,unused_imports,clippy::all)]\nmod ruvue_ui {\nuse ::ruvue::*;\n"
                'concat!(env!("CARGO_MANIFEST_DIR"),"/target/ruvue/app.rvui")\n'
                "&document().plan,FACTORIES,native_full()\nmod rv_component {}\n"
                'const CATALOG:&str="catalog";\nconst FIELDS:&[u8]=&[];\n'
                "const FACTORIES:&[ruvue_runtime::native_view::Factory]=&["
                "rv_component::binding::create,::rufluent::views::__factory_"
                + "a"
                * 64
                + "];\n"
                "const DEMAND_SAFE:bool=false;\npub(super) fn run() { main() }\n}\n"
                "pub fn run() {ruvue_ui::run()}\n"
            )

            def split(text):
                source.write_text(text, encoding="utf8")
                return dev.split_host(base, "example")

            host, launch = split(code)
            self.assertNotIn("__factory_", host)
            self.assertIn("Factory;2]", launch)
            new_host, new_launch = split(code.replace("a" * 64, "b" * 64))
            self.assertEqual(new_host, host)
            self.assertNotEqual(new_launch, launch)
            self.assertNotEqual(split(code.replace("catalog", "changed"))[1], launch)
            for token in (
                "use ::ruvue::*;",
                "native_full()",
                "const CATALOG:",
                "app.rvui",
            ):
                self.assertIsNone(split(code.replace(token, "unknown")))
            self.assertIsNone(
                split(code.replace("const CATALOG:", "const CATALOG:const CATALOG:"))
            )

    def test_ci_does_not_select_local_hosts(self):
        env = {"CI": "true", "RUFLUENT_DEV_HOST": "foreign"}
        self.assertEqual(dev.stable_hosts({}, ["buttons"], env), [])
        self.assertNotIn("RUFLUENT_DEV_HOST", env)

    def test_interrupted_or_modified_receipt(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "dev.json"
            path.write_bytes(b"{")
            self.assertEqual(dev.read(path), {})
            path.write_text(json.dumps(dict(self.old, checksum=dev.checksum(self.old))))
            self.assertEqual(dev.read(path), self.old)
            path.write_text(path.read_text().replace("valid", "stale"))
            self.assertEqual(dev.read(path), {})


if __name__ == "__main__":
    unittest.main()
