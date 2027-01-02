"""Exercise mode, input, state and pixel checks without starting a browser."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import portable_native as native
from portable_native import BASE, TABLE, actions, check_mode, compare


class NativeChecks(unittest.TestCase):
    def test_package_font(self):
        css = native.ENTRY.read_text(encoding="utf8")
        relative = native.FONT_ASSET.relative_to(native.ENTRY.parents[1]).as_posix()
        self.assertIn(f'url("../{relative}")', css)
        self.assertIn('<RFluentProvider class="board">', css)
        self.assertEqual(css.count("--fontFamilyBase:"), 1)
        self.assertRegex(css, r'\.board\s*\{[^}]*--fontFamilyBase:\s*"PortableInter"')
        with tempfile.TemporaryDirectory() as folder:
            asset = Path(folder) / "fonts" / native.FONT_ASSET.name
            with patch.object(native, "FONT_ASSET", asset):
                native.stage_font()
                expected = native.font_identity(native.TOOLS / native.FONT)
                self.assertEqual(native.font_identity(asset), expected)
                asset.write_bytes(b"changed")
                self.assertNotEqual(native.font_identity(asset), expected)

    def test_modes(self):
        case = dict(execution="rust-view", engine="native", behavior="rust", diagnostics=[],
                    requiresVm=False, viewFormat="rvui-binary-v12")
        check_mode(case, "rvui")
        with self.assertRaises(ValueError):
            check_mode(case, "static")
        case.pop("viewFormat")
        with self.assertRaises(ValueError):
            check_mode(case, "rvui")
        case["execution"] = "static-rust"
        check_mode(case, "static")
        case["requiresVm"] = True
        with self.assertRaises(ValueError):
            check_mode(case, "static")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        key = "light-1"
        case = TABLE[key]
        obs = json.loads((BASE / "observed.json").read_bytes())["observations"][key]
        steps = []
        for op in actions(self.root, key, case):
            step = dict(action=next(iter(op)), ok=True)
            if "screenshot" in op:
                path = Path(op["screenshot"])
                state = path.stem.removeprefix(key + "-")
                shutil.copyfile(BASE / key / (state + ".png"), path)
                nodes = []
                for c in obs[state]["controls"]:
                    box = dict(zip(("x", "y", "width", "height"), c["box"], strict=True))
                    nodes.append(dict(type="label" if c["text"] == "Project" else "button",
                                      label=c["text"], layoutBounds=box, disabled=c["disabled"],
                                      focused=c["focused"], ariaPressed={"true": True, "false": False,
                                                                       None: None}[c["pressed"]]))
                    nodes.append(dict(type="span", label=c["text"], layoutBounds=dict(width=c["textWidth"])))
                steps[-1]["elements"] = nodes
            steps.append(step)
        self.nodes = next(step["elements"] for step in steps if step["action"] == "tree")
        self.args = self.root, key, case, obs, dict(steps=steps), self.root

    def test_identical(self):
        self.assertEqual(compare(*self.args)[1], [])

    def test_font_without_layout_change(self):
        self.nodes[1]["layoutBounds"]["width"] -= 2
        self.assertEqual([i[2] for i in compare(*self.args)[1]], ["fontAdvance"])

    def test_state_and_geometry(self):
        self.nodes[0]["focused"] = True
        self.nodes[0]["layoutBounds"]["width"] += 2
        self.assertEqual([i[2] for i in compare(*self.args)[1]], ["state", "layout"])

    def test_pixel_failure(self):
        Image.new("RGB", (416, 64)).save(self.root / "light-1-rest.png")
        issues = compare(*self.args)[1]
        self.assertEqual({i[2] for i in issues}, {"expanded", "pixels"})
        self.assertTrue((self.root / "light-1-rest.diff.png").is_file())


if __name__ == "__main__":
    unittest.main()
