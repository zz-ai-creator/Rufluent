import tempfile
import unittest
from pathlib import Path

from PIL import Image

from visual_contract import FONT, FAMILY, digest, seal, verify


class Baseline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.frame = self.root / "sample" / "rest.png"
        self.frame.parent.mkdir()
        Image.new("RGB", (8, 6)).save(self.frame)
        tools = Path(__file__).resolve().parent
        self.states = {"sample": dict(width=4, height=3, scale=2, states=[dict(id="rest")])}
        self.env = dict(chrome="test", platform="test", profile="test", fonts={FAMILY: digest(tools / FONT)})
        self.args = self.root, tools, ["reference/package-lock.json"], self.states, self.env
        seal(*self.args)
        self.manifest = self.root / "manifest.json"

    def test_read_only(self):
        before = digest(self.manifest)
        self.assertEqual(verify(*self.args)["cases"], ["sample"])
        with self.assertRaises(FileExistsError):
            seal(*self.args)
        self.assertEqual(before, digest(self.manifest))

    def test_changed(self):
        Image.new("RGB", (8, 6), "white").save(self.frame)
        with self.assertRaisesRegex(ValueError, "digest"):
            verify(*self.args)

    def test_missing(self):
        self.frame.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            verify(*self.args)
        self.assertFalse(self.frame.exists())

    def test_input(self):
        self.states["sample"]["states"][0]["action"] = "click"
        with self.assertRaisesRegex(ValueError, "inputsSha256"):
            verify(*self.args)

    def test_font(self):
        self.env["fonts"].clear()
        with self.assertRaisesRegex(ValueError, "Font identity"):
            verify(*self.args)

    def test_duplicate(self):
        self.manifest.write_text('{"cases":[],"cases":[]}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            verify(*self.args)

    def test_unsafe(self):
        with self.assertRaisesRegex(ValueError, "relative path"):
            verify(self.root, self.args[1], ["../Cargo.toml"], self.states, self.env)


if __name__ == "__main__":
    unittest.main()
