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

from partial_raster import failed_regions, has_margins, read_probe, regions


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


    def test_replay_keeps_original_and_clips_extra_margin(self):
        box = dict(x=1, y=2, width=10, height=11)
        avatar = dict(groups=[dict(name="g", box=box, items=[dict(name="a", avatar=box)])])
        old = dict(regions(avatar, 2, (30, 32), False))
        self.assertEqual(old, {"viewport": None, "g": (-4, -2, 28, 32), "g/a": (-4, -2, 28, 32)})
        current = dict(regions(avatar, 2, (30, 32), True))
        self.assertEqual(current["g/a"], old["g/a"])
        self.assertEqual(current["g/a +4px"], (0, 0, 30, 32))
        cases = {"dark-2": {"frames": [old]}}
        self.assertFalse(has_margins(cases))
        cases["light-2"] = {"frames": [current]}
        self.assertTrue(has_margins(cases))
        swatches = dict(boxes=[dict(box, cls="fui-" + k) for k in
                              ["SwatchPicker", "SwatchPickerRow", "ImageSwatch", "ColorSwatch"]])
        result = dict(regions(swatches, 2, (30, 32), True))
        self.assertEqual(result["1-fui-ColorSwatch"], (2, 4, 22, 26))
        self.assertEqual(result["0-fui-SwatchPickerRow +4px"], (0, 0, 30, 32))
        self.assertEqual(len(result), 9)

    def test_diagnostic_never_cancels_ordinary_failures(self):
        def row(a, b, c):
            return dict(limit=10, ordinary=dict(over8=a), full=dict(over8=b),
                        referenceChange=dict(over8=c))
        data = dict(a=row(11, 11, 15), b=row(11, 10, 11), c=row(11, 9, 10), d=row(10, 20, 11))
        self.assertEqual(failed_regions({"x": [{"regions": data}]}), {
            "bothReferencesFail": [["x", 0, "a"]],
            "referenceChangeExceedsLimit": [["x", 0, "b"]],
            "combinedOnly": [["x", 0, "c"]],
        })


if __name__ == "__main__":
    unittest.main()
