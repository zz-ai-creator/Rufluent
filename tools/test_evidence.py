"""Offline checks for incomplete, altered and stale evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evidence import artifacts, digest, sources, verify


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "native-capture.json"
        files = {}
        for name in artifacts("native"):
            path = self.root / name
            path.write_bytes(b"original")
            files[name] = digest(path)
        self.data = dict(scale=1, sources=sources("native"), files=files)
        self.manifest.write_text(json.dumps(self.data))
        verify(self.root, 1, "native")

    def test_incomplete(self):
        self.manifest.unlink()
        with self.assertRaisesRegex(ValueError, "Missing completed"):
            verify(self.root, 1, "native")

    def test_stale(self):
        self.data["sources"].pop("apps/fixtures/App.ruvue")
        self.manifest.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Stale"):
            verify(self.root, 1, "native")

    def test_wrong_scale(self):
        with self.assertRaisesRegex(ValueError, "Stale"):
            verify(self.root, 2, "native")

    def test_replaced(self):
        (self.root/"dark-native-button-focus.png").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed capture"):
            verify(self.root, 1, "native")


if __name__ == "__main__":
    unittest.main()
