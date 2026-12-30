"""Offline checks for the SpinButton request sampler."""
import unittest

from spin_calls import examine, history, instrument


def compare(actions, native, web):
    rows = [{"label": label, "action": {action: 1},
             "requests": [["Limit", "step", n] for n in requests]}
            for (label, action), requests in zip(actions, web, strict=True)]
    snapshots = [[{"text": "Limit " + "".join(f"{n}," for n in values) + "|end"}]
                 for values in native]
    return examine(rows, snapshots, "Limit", "Limit ")


class CallbackTests(unittest.TestCase):
    press = [("Limit", a) for a in ("pointerDown", "advanceMs", "pointerUp", "advanceMs")]

    def test_only_adds_reads(self):
        rows = [{"label": "Limit", "action": {"pointerDown": [1, 2]}}]
        original = [rows[0]["action"], {"inspect": "Limit"}, {"tree": True}]
        actions, added = instrument(rows, original)
        self.assertEqual(added, [2])
        self.assertEqual([a for i, a in enumerate(actions) if i not in added], original)
        with self.assertRaises(AssertionError):
            instrument(rows, original[:1] + [{"inspect": "Rejected"}])

    def test_matching_and_reference_only_repeat(self):
        calls = [[3], [3, 4], [3, 4], [3, 4]]
        stable = compare(self.press, calls, calls)
        self.assertEqual(stable["differences"], [])
        self.assertEqual([s["phase"] for s in stable["samples"]],
                         ["holding", "holding", "release", "idle"])
        self.assertEqual(compare(self.press, calls, calls[:3] + [[3, 4, 4]])["differences"], [3])

    def test_first_divergence_even_if_final_totals_match(self):
        early = [[3, 4]] * 4
        later = [[3], [3, 4], [3, 4], [3, 4]]
        self.assertEqual(compare(self.press, early, later)["differences"], [0])

    def test_native_must_stop_even_if_reference_repeats(self):
        for edge in ("pointerUp", "pointerMove"):
            actions = self.press.copy()
            actions[2] = ("Limit", edge)
            for i in (2, 3):
                with self.subTest(edge=edge, index=i):
                    late = [[3]] * i + [[3, 3]] * (4 - i)
                    self.assertEqual(compare(actions, late, late)["differences"], [i])

    def test_bad_samples(self):
        for bad in ("Limit 3|end", "Limit nan,|end", "Limit inf,|end", "Trace |end"):
            with self.assertRaises(ValueError):
                history([{"text": bad}], "Limit ")
        self.assertEqual(history([{"text": "Limit |end"}], "Limit "), [])
        calls = [[3]] * 4
        with self.assertRaises(ValueError):
            compare(self.press, calls[:-1], calls)
        with self.assertRaises(ValueError):
            compare(self.press[:2], calls[:2], calls[:2])
        with self.assertRaises(ValueError):
            compare([self.press[0], ("Rejected", "pointerUp")], calls[:2], calls[:2])
        with self.assertRaises(AssertionError):
            compare(self.press, [[3], [5], [5], [5]], calls)


if __name__ == "__main__":
    unittest.main()
