import unittest

from PIL import Image

from editor_content import NAMES, check_state, parts, pixel_parts
from theme_regions import exact_pixels


class EditorContentTest(unittest.TestCase):
    def test_pairing_and_state(self):
        nodes = []
        for name in sorted(NAMES):
            nodes.append(dict(role="Group", type="div", label=name))
            nodes.append(dict(role="Textbox", type="input", label=name, disabled=False,
                              value="125", focused=False))
        rows = [dict(name="medium-both", input={}, value="125", focused=False, disabled=False)]
        self.assertEqual(list(check_state(nodes[::-1], rows)), [])
        target = parts(nodes)["medium-both/input"]
        for field, changed in (("focused", True), ("disabled", True), ("value", "")):
            target[field] = changed
            self.assertEqual(list(check_state(nodes, rows)), [["medium-both", field, changed, rows[0][field]]])
            target[field] = rows[0][field]
        for invalid in (nodes[:-1], nodes + [nodes[-1]]):
            with self.assertRaises(ValueError):
                parts(invalid)

    def test_collapsed_search_content(self):
        row = dict(name="medium-search", focused=False, before=dict(box=[1, 1, 20, 20]),
                   after=dict(box=[100, 12, 0, 0], overflow="hidden"), dismiss=dict(box=[100, 12, 20, 0]))
        self.assertEqual([p["name"] for p in pixel_parts([row])], ["medium-search/before"])
        with self.assertRaises(ValueError):
            list(pixel_parts([dict(row, focused=True)]))
        row["after"]["overflow"] = "visible"
        with self.assertRaises(ValueError):
            list(pixel_parts([row]))

    def test_exact_threshold_and_local_damage(self):
        diff = Image.new("L", (840, 432), 8)
        diff.paste(9, (10, 10, 12, 12))
        self.assertEqual(exact_pixels(diff, 1, [10, 10, 20, 20]), ([4, 9], False))
        diff.putpixel((13, 10), 9)
        self.assertEqual(exact_pixels(diff, 1, [10, 10, 20, 20]), ([5, 9], True))
        self.assertFalse(exact_pixels(diff, 1, [0, 0, 840, 432])[1])


if __name__ == "__main__":
    unittest.main()
