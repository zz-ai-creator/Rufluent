"""Exercise the narrow dropdown checks without starting a host."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from dropdown_narrow import PROFILES, check_reference_files, compare_tree, read_references
from visual_matrix import digest


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        base = Path("target/rust")
        base.mkdir(exist_ok=True, parents=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=base)))
        self.sources = [self.root / f"{theme}-{scale}.json" for theme, scale in PROFILES]

    def write_profiles(self, **fields):
        for path in self.sources:
            path.write_text(json.dumps(dict(version="9.75.0", browser="159", states=[], **fields)))

    def matrix(self, grid=None, recheck=False):
        args = SimpleNamespace(reference=self.root, pixel_grid=grid, recheck=recheck)
        return SimpleNamespace(args=args, root=self.root, report={})

    def test_unmarked_archives_keep_the_original_report(self):
        self.write_profiles()
        (self.root / "report.json").write_text('{"cases": {}}')
        for grid in (None, "logical", "device"):
            matrix = self.matrix(grid, recheck=True)
            self.assertEqual(len(read_references(matrix)), 6)
            self.assertEqual(matrix.report, {})

    def test_marked_profiles_require_explicit_matching_grid(self):
        for grid, other in (("logical", "device"), ("device", "logical")):
            self.write_profiles(pixelGrid=grid)
            matrix = self.matrix(grid)
            self.assertEqual(len(read_references(matrix)), 6)
            self.assertEqual(matrix.report["reference"], {
                "pixelGrid": grid, "browser": "159", "hashes": {p.name: digest(p) for p in self.sources}})
            for mismatch in (None, other):
                with self.assertRaisesRegex(ValueError, "grid mismatch"):
                    read_references(self.matrix(mismatch))

    def test_no_mixed_or_missing_declarations(self):
        self.write_profiles(pixelGrid="logical")
        for fields, reason in [({}, "mix"), ({"pixelGrid": None}, "grid mismatch"),
                               ({"pixelGrid": "device"}, "grid mismatch"),
                               ({"pixelGrid": "logical", "browser": "160"}, "browser version"),
                               ({"pixelGrid": "logical", "browser": ""}, "browser version")]:
            self.sources[-1].write_text(json.dumps({"version": "9.75.0", **fields}))
            with self.assertRaisesRegex(ValueError, reason):
                read_references(self.matrix("logical"))

    def test_reference_bytes_pinned_across_capture_and_replay(self):
        self.write_profiles(pixelGrid="device")
        matrix = self.matrix("device")
        read_references(matrix)
        check_reference_files(matrix)
        (self.root / "report.json").write_text(json.dumps(matrix.report))
        read_references(self.matrix("device", recheck=True))
        path = self.sources[1]
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "during scoring"):
            check_reference_files(matrix)
        with self.assertRaisesRegex(ValueError, "since capture"):
            read_references(self.matrix("device", recheck=True))
        self.write_profiles()
        with self.assertRaisesRegex(ValueError, "since capture"):
            read_references(self.matrix("device", recheck=True))


def fixture():
    def node(x, y, width, height, **values):
        return dict(template=len(nodes), role=None, focused=False,
                    layoutBounds=dict(x=x, y=y, width=width, height=height)) | values

    nodes = []
    control = dict(label="Language 96", value="English (system language)",
                   focused=True, expanded=True, active="Auto",
                   root=[640, 0, 96, 32], button=[640, 0, 96, 32],
                   caption=[653, 6, 48, 20], arrow=[705, 6, 20, 20])
    popup = dict(box=[486, 34, 250, 74], options=[
        dict(label=control["value"], selected=True, box=[490, 38, 242, 32]),
        dict(label="Auto", selected=False, box=[490, 72, 242, 32])])
    nodes.append(node(*control["root"]))
    nodes.append(node(*control["button"], role="ComboBox", label=control["label"],
                      value=control["value"], expanded=True, focused=True,
                      controls="menu", activeDescendant="menu-auto"))
    nodes.append(node(*control["caption"], text=control["value"]))
    nodes.append(node(*control["arrow"]))
    nodes.append(node(*popup["box"], role="ListBox"))
    for option in popup["options"]:
        nodes.append(node(*option["box"], role="Option",
                          label=option["label"], selected=option["selected"]))
    return nodes, dict(controls=[control], listbox=popup)


class NarrowTest(unittest.TestCase):
    def test_selection_is_independent_of_active_option(self):
        tree, state = fixture()
        issues = []
        errors = compare_tree(tree, state, 13, issues)
        self.assertEqual(issues, [])
        self.assertEqual(max(errors.values()), 0)
        tree[1].update(activeDescendant="menu-system", value="English…")
        tree[-1]["selected"] = True
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues],
                         ["Language 96 value", "Language 96 active", "options"])

    def test_popup_must_stay_inside_even_with_subpixel_rounding(self):
        tree, state = fixture()
        tree[4]["layoutBounds"]["x"] += 0.4
        issues = []
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues], ["viewport fit"])

    def test_arrow_containment_is_independent_of_reference_box(self):
        tree, state = fixture()
        state["controls"][0]["arrow"][0] = 717
        tree[3]["layoutBounds"]["x"] = 717
        issues = []
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues], ["Language 96 arrow containment"])


if __name__ == "__main__":
    unittest.main()
