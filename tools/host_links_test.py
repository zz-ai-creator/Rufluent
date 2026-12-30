"""Exercise Cargo host provenance with small, synthetic build trees."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from .host_links import verify_links
else:
    from host_links import verify_links


KEY = "0123456789abcdef" * 2
HOST = f"ruvue-{KEY}"
RUNTIME = "ruvue-runtime"
ENGINE = "ruvis"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def dep_info(artifact, *sources):
    files = " ".join(p.as_posix().replace(" ", "\\ ") for p in sources)
    line = f"{artifact.as_posix()}: {files}\n"
    write(artifact.with_suffix(".d"), line.encode())


class HostLinksTest(unittest.TestCase):
    def setUp(self):
        target = Path(__file__).resolve().parents[1] / "target"
        target.mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=target)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.roots = {name: self.root / name for name in (RUNTIME, ENGINE)}
        for name, root in self.roots.items():
            write(root / "Cargo.toml", f'[package]\nname = "{name}"\n'.encode())
        cache = self.root / "cache"
        self.debug = cache / "ruvis" / "cargo" / "debug"
        host = cache / "hosts" / KEY
        self.exe = write(host / "app.exe", b"fixture executable")
        manifest = f'[package]\nname = "{HOST}"\nversion = "0.0.0"\n'
        write(host / "Cargo.toml", manifest.encode())
        self.main = write(host / "main.rs", b"fn main() {}")
        compiled = write(self.debug / f"{HOST}.exe", self.exe.read_bytes())
        dep_info(compiled, self.main, *(p / "src/lib.rs" for p in self.roots.values()))
        self.compiled = compiled
        self.engine = self.unit(ENGINE, 1)
        self.runtime = self.unit(RUNTIME, 2, [self.engine])
        self.unit(HOST, 3, [self.runtime])

    def unit(self, package, number, deps=(), root=None, crate=None):
        unit_id = f"{number:016x}"
        build = self.debug / "build" / package / unit_id
        crate = crate or package.replace("-", "_")
        if package == HOST:
            label = f"bin-{HOST}"
            artifact = write(build / "out" / f"{crate}-{unit_id}.exe", self.exe.read_bytes())
            source = self.main
        else:
            label = f"lib-{crate}"
            artifact = write(build / "out" / f"lib{crate}-{unit_id}.rlib", crate.encode())
            source = write((root or self.roots[package]) / "src" / "lib.rs", b"")
        dep_info(artifact, source)
        stamp = bytes.fromhex(f"1234567890abcd{number:02x}")
        fingerprint = write(build / "fingerprint" / label, stamp.hex().encode())
        write(fingerprint.with_suffix(".json"), json.dumps({"deps": deps}).encode())
        return [0, crate, False, int.from_bytes(stamp, "little")]

    def check_valid(self):
        result = verify_links(self.exe, self.roots)
        self.assertEqual(set(result["links"]), set(self.roots))
        self.assertEqual(result["sha256"], hashlib.sha256(self.exe.read_bytes()).hexdigest())

    def test_transitive_links(self):
        self.check_valid()

    def bind_library(self, crate):
        package = "ruvis-accesskit-windows"
        root = self.root / "vendor" / "accesskit_windows"
        self.roots[package] = root
        write(root / "Cargo.toml", f'[package]\nname = "{package}"\n[lib]\nname = "{crate}"\n'.encode())
        dep_info(self.compiled, self.main, *(p / "src/lib.rs" for p in self.roots.values()))
        self.unit(ENGINE, 1, [self.unit(package, 4, crate=crate)])

    def test_custom_library_name_keeps_package_fingerprint(self):
        self.bind_library("accesskit_windows")
        self.check_valid()
        self.unit(ENGINE, 1, [[0, "accesskit_windows", False, self.runtime[3]]])
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_reject_custom_library_name_collision(self):
        self.bind_library("ruvue_runtime")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_reject_facade_masking_custom_library(self):
        self.bind_library("accesskit_windows")
        self.api_target("accesskit_windows")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_release_fingerprint_and_wrong_profile(self):
        release = self.debug.with_name("release")
        self.debug.rename(release)
        result = verify_links(self.exe, self.roots)
        self.assertEqual(result["profile"], "release")
        self.assertEqual(set(result["links"]), set(self.roots))
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots, profile="dev")

    def test_duplicate_compiled_binary_requires_profile(self):
        release = self.debug.with_name("release")
        write(release / self.compiled.name, self.exe.read_bytes())
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)
        result = verify_links(self.exe, self.roots, profile="dev")
        self.assertEqual(result["profile"], "dev")

    def test_unreferenced_old_build_is_ignored(self):
        self.unit(RUNTIME, 4, root=self.root / "old-runtime")
        self.check_valid()

    def test_mismatched_executable(self):
        self.exe.write_bytes(b"other executable")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_library_missing_from_binary_dep_info(self):
        dep_info(self.compiled, self.main, self.roots[RUNTIME] / "src/lib.rs")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def api_target(self, name):
        host = self.exe.parent
        with (host / "Cargo.toml").open("a") as manifest:
            manifest.write(f'[lib]\nname = "{name}"\npath = "ruvue_api.rs"\n')
        source = write(host / "ruvue_api.rs", b"pub use ruvue_runtime;")
        dep_info(self.compiled, self.main, source, *(p / "src/lib.rs" for p in self.roots.values()))
        build = self.debug / "build" / HOST / "0000000000000004"
        lib = write(build / "out" / f"lib{name}-0000000000000004.rlib", b"api")
        dep_info(lib, Path("ruvue_api.rs"))
        stamp = write(build / "fingerprint" / f"lib-{name}", b"1122334455667788")
        write(stamp.with_suffix(".json"), json.dumps({"deps": [self.runtime]}).encode())
        edge = [0, name, False, int.from_bytes(bytes.fromhex(stamp.read_text()), "little")]
        self.unit(HOST, 3, [edge])
        return lib

    def test_generated_api_uses_host_package(self):
        self.api_target("ruvue")
        links = verify_links(self.exe, self.roots)["links"]
        self.assertEqual(set(links), {*self.roots, "ruvue"})
        self.assertEqual(links["ruvue"]["generatedApi"], hashlib.sha256(b"pub use ruvue_runtime;").hexdigest())

    def test_reject_generated_api_from_another_host(self):
        lib = self.api_target("custom_api")
        dep_info(lib, write(self.root / "other/ruvue_api.rs", b"pub use ruvue_runtime;"))
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_reject_api_masking_runtime(self):
        self.api_target("ruvue_runtime")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_swapped_dependency_fingerprint(self):
        swapped = [*self.engine[:3], self.runtime[3]]
        self.unit(RUNTIME, 2, [swapped])
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_absent_dependency_despite_cached_artifact(self):
        self.unit(RUNTIME, 2, [])
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)

    def test_unexpected_source_path(self):
        self.unit(ENGINE, 1, root=self.root / "ruvis-old")
        with self.assertRaises(ValueError):
            verify_links(self.exe, self.roots)


if __name__ == "__main__":
    unittest.main()
