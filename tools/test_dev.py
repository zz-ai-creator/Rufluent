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
