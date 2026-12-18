import json
from pathlib import Path
import unittest

from PIL import Image
from card_pixels import classify

from card_contract import geometry, reference_boxes


class CardContract(unittest.TestCase):
    def setUp(self):
        self.case = {"boxes": json.loads(Path(__file__).with_name("fixtures").joinpath("card-layout.json").read_bytes())}
        self.boxes = reference_boxes(self.case)

    def test_exact(self):
        self.assertEqual(geometry(self.case, self.boxes), {})

    def test_missing_part(self):
        del self.boxes["part-10"]
        with self.assertRaises(ValueError):
            geometry(self.case, self.boxes)

    def test_right_edge(self):
        box = self.boxes["Share"]
        self.boxes["Share"] = dict(box, x=box["x"]+1, width=box["width"]+1)
        self.assertEqual(geometry(self.case, self.boxes), {"Share":2})

    def test_regions_do_not_overlap(self):
        original = Image.new("RGB",(400,480))
        changed = original.copy()
        for pos in ((1,1),(18,18),(80,40),(32,400),(120,395)):
            changed.putpixel(pos,(0,0,1))
        self.assertEqual(classify(original, changed, self.case["boxes"], 1),
                         dict(outside=1, surface=1, content=1, logo=1, preview=1))
