import unittest

from circle_attribution import classify


class CircleAttributionTest(unittest.TestCase):
    def test_strict_masks_are_independent(self):
        for a, b, n, expected in [(0, 9, 8, None), (0, 8, 9, "combined"),
                                  (0, 9, 10, "web"), (0, 0, 11, "native"), (0, 10, 20, "both")]:
            with self.subTest(a=a, b=b, n=n):
                result = classify(0, 0, (0, a, 0), (0, b, 0), (0, n, 0), [])
                self.assertEqual(result and result["kind"], expected)

    def test_all_edges_and_interior_are_retained(self):
        disks = [("left", 0.5, 0.5, 4), ("right", 8.5, 0.5, 4)]
        for x, y, expected in [(4, 0, ["left", "right"]), (0, 0, []),
                               (0, 5, ["left"]), (0, 6, [])]:
            result = classify(x, y, (0, 0, 0), (0, 0, 0), (0, 0, 9), disks)
            self.assertEqual(result["edges"], expected)


if __name__ == "__main__":
    unittest.main()
