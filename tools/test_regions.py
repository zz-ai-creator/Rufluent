"""Reject unclassified changes around the focused control."""
import unittest
from PIL import Image
from regions import classify


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.rest = Image.new("RGB", (60, 80), "white")
        self.native = self.rest.copy()
        self.native.paste((15,108,189), (14,24,46,26))
        self.web = self.native.copy()
        self.controls = [dict(tag="select", x=10, y=6, width=40, height=20)]

    def result(self, state="select-focus"):
        return classify(self.web,self.native,self.controls,1,state,self.rest)

    def test_partial_coverage(self):
        self.web.putpixel((9,24), (226,237,247))
        for state in ("select-focus","select-press"):
            result = self.result(state)
            self.assertEqual(result["counts"], {"select.cornerFringe":1})
            self.assertEqual(result["straightEdgeMismatch"], 0)
            low,high = result["cornerFringe"][0]["coverage"]
            self.assertLess(low,0.12)
            self.assertGreater(high,0.12)

    def test_wrong_color_solid_and_distance(self):
        self.web.putpixel((9,24), (226,237,240))
        self.web.putpixel((9,25), (15,108,189))
        self.web.putpixel((8,24), (226,237,247))
        self.assertEqual(self.result()["counts"], {"outside":3})

    def test_popup_and_line_bounds(self):
        self.web.putpixel((10,26), (1,2,3))
        self.web.putpixel((9,26), (1,2,3))
        self.web.putpixel((20,25), (15,108,188))
        result = self.result("select-press")
        self.assertEqual(result["counts"]["select.popup"], 1)
        self.assertEqual(result["counts"]["outside"], 1)
        self.assertEqual(result["straightEdgeMismatch"], 1)


if __name__ == "__main__":
    unittest.main()
