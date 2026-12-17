"""Negative controls for shared-coordinate and curved edge measurements."""
import unittest
from PIL import Image

from avatar_edges import measure


class AvatarEdges(unittest.TestCase):
    def setUp(self):
        self.a = Image.new("RGB",(144,144),"white")
        self.b = self.a.copy()
        self.web = dict(box=dict(x=56,y=56,width=32),radius="10000px")
        self.native = dict(ink=[[55,55,88,88],[56,56,88,88]],
                           samples=[[180,180,180],[120,120,120]])
        self.a.putpixel((71,56),(180,180,180))
        for im in (self.a,self.b):
            im.putpixel((72,57),(120,120,120))

    def scan(self):
        return measure([self.a,self.b],self.web,self.native,1,0)

    def test_edge_difference_stays_visible(self):
        result = self.scan()
        self.assertEqual(result["changed"],1)
        self.assertEqual(result["outside"],0)
        self.assertEqual(result["fixed"],[(120,120,120)]*2)
        self.assertEqual(result["points"],[(71,56),(72,57)])

    def test_unexplained_exterior(self):
        self.b.putpixel((72,53),(180,180,180))
        self.assertEqual(self.scan()["outside"],1)

    def test_changed_interior(self):
        self.a.putpixel((72,57),(121,120,120))
        self.assertNotEqual(*self.scan()["fixed"])

    def test_stale_samples(self):
        self.a.putpixel((71,56),(181,180,180))
        with self.assertRaises(ValueError):
            self.scan()
