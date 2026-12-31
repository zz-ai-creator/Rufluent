import unittest

from click_timing_audit import align


def records(*actions):
    return [(a, {"action": next(iter(a)), "ok": True}) for a in actions]


class ClickTimingTest(unittest.TestCase):
    press = {"clickAt": [10, 20]}
    wait = {"advanceMs": 5001}

    def test_click_and_pointer_sequences(self):
        for tail in ([self.press], [{"pointerDown": [1, 2]}],
                     [{"pointerMove": [1, 2]}, {"pointerDown": [1, 2]}]):
            a = records(self.press, *tail)
            self.assertEqual(align(a, records(self.press, self.wait, *tail)), [1])

    def test_reject_changed_result(self):
        b = records(self.press, self.wait, self.press)
        b[-1][1]["focused"] = True
        with self.assertRaises(ValueError):
            align(records(self.press, self.press), b)

    def test_reject_unrelated_delay(self):
        for tail in ([], [{"key": "Tab"}], [{"pointerMove": [0, 0]}],
                     [{"pointerMove": [0, 0]}, {"pointerDown": [0, 1]}]):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                align(records(self.press, *tail), records(self.press, self.wait, *tail))

    def test_reject_changed_coordinate_or_duration(self):
        original = records(self.press, self.press)
        for steps in (records(self.press, self.wait, {"clickAt": [11, 20]}),
                      records(self.press, {"advanceMs": 5000}, self.press)):
            with self.assertRaises(ValueError):
                align(original, steps)


if __name__ == "__main__":
    unittest.main()
