"""Keep repaint probes out of the normal avatar and swatch comparisons."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from partial_raster import read_probe


class RasterInputTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.path = self.folder / "light-1.json"

    def reject(self, name, option):
        script = Path(__file__).with_name(name + ".py")
        args = [str(script), str(script), "no-renderer", str(self.folder), option]
        stream = io.StringIO()
        with (patch.object(sys, "argv", args), patch("tempfile.mkdtemp", return_value=str(self.folder)),
              patch("subprocess.run", side_effect=AssertionError("unexpected host")),
              contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream),
              self.assertRaises(SystemExit) as exit_code):
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(exit_code.exception.code, 2)
        self.assertIn("raster diagnostic", stream.getvalue())

    def test_only_diagnostics_accept_full_raster_and_restored_frames(self):
        ordinary = dict(version="9.75.0", browser="test", states=[])
        for mode in ("disable-partial-raster", "restore-frame"):
            with self.subTest(mode=mode):
                self.path.write_text(json.dumps(dict(ordinary, probe=mode)), encoding="utf-8")
                self.reject("avatar_groups", "--local-dir")
                self.reject("swatches", "--sizes")
                self.assertEqual(read_probe(self.folder, "light-1", ordinary)["probe"], mode)

    def test_swatches_also_reject_old_frame_only_repaint_metadata(self):
        for extra in (dict(probe="repaint"), dict(states=[dict(repaintKind="both")]),
                      dict(states=[dict(repaint=[])])):
            with self.subTest(extra=extra):
                self.path.write_text(json.dumps(extra), encoding="utf-8")
                self.reject("swatches", "--sizes")


if __name__ == "__main__":
    unittest.main()
