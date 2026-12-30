import unittest

from PIL import Image

from slider_geometry import compare_parts


class SliderGeometryTest(unittest.TestCase):
    def setUp(self):
        box = dict(x=12, y=12, width=16, height=16)
        self.tree = [dict(template=i, role="Slider" if i == 2 else None, label="Gain",
                          type="input" if i == 2 else "div", accessibilityHidden=i > 2,
                          layoutBounds=dict(box)) for i in [0, *range(2, 12)]]
        self.tree.append(dict(template=None))
        self.rows = [dict(label="Gain", root=box, input=box, rail=box, thumb=box)]
        self.diff = Image.new("L", (64, 64))

    def issues(self):
        issues = []
        compare_parts(self.tree[::-1], self.rows, 1, self.diff, [], issues, "test")
        return [issue[1] for issue in issues]

    def test_template_without_optional_ring(self):
        self.assertEqual(self.issues(), [])
        self.tree.append(dict(self.tree[1]))
        with self.assertRaises(ValueError):
            self.issues()
        self.tree.pop()
        self.tree.pop(2)
        with self.assertRaises(KeyError):
            self.issues()

    def test_root_precedes_input_with_or_without_legacy_decoration(self):
        self.tree.append(dict(self.tree[0], template=1, accessibilityHidden=True))
        self.assertEqual(self.issues(), [])
        self.tree.pop()
        self.tree[0]["template"] = 1
        self.assertEqual(self.issues(), [])
        self.tree[0]["layoutBounds"] = dict(x=14, y=12, width=16, height=16)
        self.assertEqual(self.issues(), ["Gain.root"])

    def test_dimensions_are_checked_even_when_edges_pass(self):
        self.tree[2]["layoutBounds"].update(x=11, width=18)
        self.assertEqual(self.issues(), ["Gain.rail"])

    def test_thumb_flat_and_local_area(self):
        self.diff.putpixel((20, 20), 1)
        self.assertEqual(self.issues(), [])
        self.diff.putpixel((20, 20), 2)
        self.assertEqual(self.issues(), ["Gain.thumb"])
        self.diff.paste(9, (12, 12, 14, 15))
        self.assertEqual(self.issues(), ["Gain.rail", "Gain.thumb"])
