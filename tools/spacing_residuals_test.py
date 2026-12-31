import unittest

from PIL import Image

from spacing_residuals import partition


class SpacingResiduals(unittest.TestCase):
    def test_overlapping_rows_and_switch_are_counted_once(self):
        web = Image.new("RGB", (6, 1))
        native = Image.new("RGB", web.size, "white")
        native.putpixel((5, 0), (8, 8, 8))
        rows = [{"box": [-1, 0, 3, 1]}, {"box": [1, 0, 2, 1]}]
        button = dict(x=2, y=0, width=2, height=1)
        frame = partition(web, native, rows, button, 1)
        self.assertEqual(frame["over8"], 5)
        self.assertEqual(frame["counts"], dict(named_only=2, next_only=1, overlap=1, outside=1))

    def test_signature_tracks_positions_and_colors_relative_to_switch(self):
        def sample(x, dx=0, rgb=(9, 0, 0)):
            web = Image.new("RGB", (6, 2))
            native = web.copy()
            native.putpixel((2*x + dx, 0), rgb)
            native.putpixel((2*x, 1), (8, x, 0))
            button = dict(x=x, y=0, width=1, height=1)
            return partition(web, native, [], button, 2)

        key = "next_signature"
        self.assertEqual(sample(0)[key], sample(2)[key])
        self.assertNotEqual(sample(0)["next_bounds"], sample(2)["next_bounds"])
        self.assertNotEqual(sample(0)[key], sample(2, dx=1)[key])
        self.assertNotEqual(sample(0)[key], sample(2, rgb=(0, 9, 0))[key])

    def test_reject_clipped_or_empty_switch(self):
        image = Image.new("RGB", (2, 1))
        for left, width in [(-1, 2), (1, 2), (0, 0)]:
            with self.assertRaises(ValueError):
                partition(image, image, [], dict(x=left, y=0, width=width, height=1), 1)


if __name__ == "__main__":
    unittest.main()
