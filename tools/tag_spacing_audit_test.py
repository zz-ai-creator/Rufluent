import unittest

from PIL import Image

from tag_spacing_audit import Replay, compare, isolated, pixels


def image(*red):
    result = Image.new("RGB", (len(red), 1))
    result.putdata([(value, 0, 0) for value in red])
    return result


class SpacingAttributionTest(unittest.TestCase):
    def test_original_metrics_must_match_even_if_issue_count_matches(self):
        run = Replay("archive")
        run.report["cases"]["light-1"] = {"layout": {"M Clear": 0}}
        with self.assertRaisesRegex(ValueError, "Archived cases"):
            run.verify_original({"issues": [], "cases": {"light-1": {"layout": {"M Clear": 1}}}})

    def test_crossed_pair_must_reproduce_the_same_regions_and_counts(self):
        issue = ["light-1-standard", "M Clear", "pixels", 32]
        runs = {
            "joined_web_joined_rust": {"issues": []},
            "split_web_split_rust": {"issues": []},
            "joined_web_split_rust": {"issues": [issue.copy()]},
            "split_web_joined_rust": {"issues": [issue.copy()]},
        }
        report = {"replays": runs, "totals": {"native_xor": 0, "original_xor": 0},
                  "frames": {"sample": {"joined_peak": 4, "split_peak": 4}}}
        self.assertTrue(isolated(report))
        runs["joined_web_joined_rust"]["issues"].append(issue)
        self.assertFalse(isolated(report))
        runs["joined_web_joined_rust"]["issues"].clear()
        runs["joined_web_split_rust"]["issues"][0][1] = "S Clear"
        self.assertFalse(isolated(report))
        runs["joined_web_split_rust"]["issues"][0] = [*issue[:-1], 31]
        self.assertFalse(isolated(report))

    def test_threshold_is_strictly_above_eight(self):
        peak, mask = pixels(image(8, 9), image(0, 0))
        self.assertEqual(peak, 9)
        self.assertEqual(mask.tobytes(), bytes([0, 255]))

    def test_same_count_different_locations(self):
        result = compare([image(0, 0), image(9, 8), image(0, 0), image(8, 9)])
        self.assertEqual(result["reference"], result["native"])
        self.assertEqual(result["native_xor"], 2)
        self.assertEqual(result["original_xor"], 0)

    def test_matched_pairs_do_not_hide_crossed_differences(self):
        result = compare([image(0), image(100), image(1), image(99)])
        self.assertEqual(result["original"], 1)
        self.assertEqual(result["reverse"], 1)
        self.assertEqual(result["joined_peak"], 1)
        self.assertEqual(result["split_peak"], 1)

    def test_dimensions_must_match(self):
        with self.assertRaises(ValueError):
            pixels(image(0, 0), image(0))


if __name__ == "__main__":
    unittest.main()
