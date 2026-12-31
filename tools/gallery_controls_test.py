"""Natural-position Gallery controls. No host or browser is needed."""
import unittest

from PIL import Image

from gallery_controls import check_row, crop_pair_key, panels, validate_inventory, validate_reference


class CropPairTest(unittest.TestCase):
    def test_pair_preserves_shape_order_and_pixel_positions(self):
        a = Image.new("RGB", (4, 2), "white")
        b = a.copy()
        b.putpixel((0, 0), (0, 0, 0))
        c = a.copy()
        c.putpixel((1, 0), (0, 0, 0))
        pair = crop_pair_key(a, b)
        self.assertEqual(pair, crop_pair_key(a.copy(), b.copy()))
        self.assertNotEqual(pair, crop_pair_key(b, a))
        self.assertNotEqual(pair, crop_pair_key(a, c))
        self.assertNotEqual(pair, crop_pair_key(Image.new("RGB", (2, 4), "white"), b))


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.rows = {f"{mode}/{view}/{cell}": dict(issues=[], pixels=100, over8=1, peak=9, flatPeak=1)
                     for mode in ("light-1", "light-2", "dark-1", "dark-2")
                     for view, names in panels.items() for cell in names.split()}
        self.keys = list(self.rows)

    def test_exact_area_and_flat_limits(self):
        validate_inventory("panels", self.rows, self.keys[::-1])
        row = self.rows[self.keys[0]]
        row.update(over8=2, flatPeak=2)
        with self.assertRaises(ValueError):
            validate_inventory("panels", self.rows, self.keys)
        row["issues"] = ["pixels", "flat"]
        validate_inventory("panels", self.rows, self.keys)
        row["peak"] = 8
        with self.assertRaises(ValueError):
            validate_inventory("panels", self.rows, self.keys)

    def test_same_count_does_not_prove_coverage(self):
        with self.assertRaises(ValueError):
            validate_inventory("panels", self.rows, self.keys[1:] + self.keys[-1:])
        self.rows[self.keys[0] + "-other"] = self.rows.pop(self.keys[0])
        with self.assertRaises(ValueError):
            validate_inventory("panels", self.rows, self.rows)


def block(x, y, width, height):
    return dict(type="div", layoutBounds=dict(x=x, y=y, width=width, height=height))


class NaturalRowTest(unittest.TestCase):
    def setUp(self):
        self.cell = dict(box=[130, 20, 96, 32], row=[100, 16, 546, 40])
        self.target = {"type": "button"}
        self.result = dict(cell="status", native=[130, 204, 96, 32], issues=[], edgeError=0)

    def score(self, *parents):
        check_row(self.result, self.cell, [*parents, self.target], self.target)
        return self.result["issues"]

    def test_legacy_frames_are_not_acceptance_references(self):
        with self.assertRaisesRegex(ValueError, "diagnostic"):
            validate_reference({}, groups=False)
        validate_reference({"layout": "gallery-rows-v1"}, groups=False)
        validate_reference({}, groups=True)

    def test_vertical_packing_and_action_wrappers(self):
        row = block(100, 200, 546, 40)
        self.assertEqual(self.score(row, block(130, 204, 96, 32)), [])
        self.assertEqual(self.result["rowEdgeError"], 0)
        self.assertEqual(self.result["nativeRow"], [100, 200, 546, 40])

    def test_both_shifted_still_fail(self):
        self.result["native"][0] += 2
        self.assertEqual(self.score(block(102, 200, 546, 40)), ["row geometry"])

    def test_does_not_pick_better_fitting_ancestor(self):
        self.assertEqual(self.score(block(100, 200, 546, 40), block(100, 200, 544, 40)),
                         ["row geometry"])
        self.assertEqual(self.result["edgeError"], 2)

    def test_one_css_pixel_is_inclusive(self):
        self.result["native"][0] += 1
        self.assertEqual(self.score(block(100, 200, 546, 40)), [])
        self.result["native"][0] += 1 / 64
        self.assertEqual(self.score(block(100, 200, 546, 40)), ["row geometry"])

    def test_vertical_offset_within_row(self):
        self.result["native"][1] += 2
        self.assertEqual(self.score(block(100, 200, 546, 40)), ["row geometry"])

    def test_missing_parent_cannot_pass(self):
        self.assertEqual(self.score(), ["missing native row"])
        self.cell["row"] = None
        with self.assertRaisesRegex(ValueError, "Missing React row"):
            self.score()


if __name__ == "__main__":
    unittest.main()
