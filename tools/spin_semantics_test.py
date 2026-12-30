"""Exercise native SpinButton semantics without a browser, compiler or renderer."""
import copy
import math
import unittest

from spin_semantics import validate


def snapshot(raw=None, number=None, accessible=None, low=None, high=None):
    return dict(role="SpinButton", ariaValueNow=raw, valueNow=number,
                accessibleValueNow=accessible, valueMin=low, valueMax=high,
                value="Pending", valueText="Pending", accessibleValueText="Pending")


class SpinSemanticsTest(unittest.TestCase):
    def test_absent_does_not_use_zero_or_minimum(self):
        sample = snapshot(low=3, high=7)
        self.assertEqual(validate(sample), "absent")
        for changes in (dict(valueNow=0), dict(accessibleValueNow=0), dict(accessibleValueNow=3)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(dict(sample, **changes))

    def test_invalid_edits_fall_back_before_clamping(self):
        for raw in ("", " ", "abc", "3.5 kg", "4e+", "3,25", "NaN", "-inf",
                    "1e999", "1_0", "１２", "\x1c2"):
            with self.subTest(raw=raw):
                self.assertEqual(validate(snapshot(raw, None, 0)), "nonnumeric")
                self.assertEqual(validate(snapshot(raw, None, 3, 3, 7)), "nonnumeric")
                self.assertEqual(validate(snapshot(raw, None, -3, None, -3)), "nonnumeric")
                with self.assertRaises(ValueError):
                    validate(snapshot(raw, None, 0, 3, 7))
                with self.assertRaises(ValueError):
                    validate(snapshot(raw, 0, 0))

    def test_zero_and_finite_numbers(self):
        for raw in ("0", "-0.0", "+0e2"):
            self.assertEqual(validate(snapshot(raw, 0, 0)), "zero")
        for raw, n in (("\t+.25 ", .25), ("-5.", -5), ("2e-1", .2), ("1e100", 1e100)):
            self.assertEqual(validate(snapshot(raw, n, n)), "numeric")
        self.assertEqual(validate(snapshot("3", 3, 3, 3, 3)), "numeric")

    def test_clamping_preserves_value_now(self):
        for sample in (snapshot("9", 9, 5, 0, 5), snapshot("-4", -4, 0, 0),
                       snapshot("0", 0, 3, 3), snapshot("4", 4, -1, None, -1)):
            self.assertEqual(validate(sample), "clamped")
            with self.assertRaises(ValueError):
                validate(dict(sample, valueNow=sample["accessibleValueNow"]))
            with self.assertRaises(ValueError):
                validate(dict(sample, accessibleValueNow=sample["valueNow"]))

    def test_reject_browser_projection_in_native_fields(self):
        sample = snapshot("0.2", 0.2, 0.2, 0, 5)
        for field in ("valueNow", "accessibleValueNow"):
            for wrong in (None, math.nextafter(0.2, 1), 0.20000000298023224):
                with self.subTest(field=field, wrong=wrong), self.assertRaises(ValueError):
                    validate(dict(sample, **{field: wrong}))

    def test_missing_keys_are_not_absence(self):
        for field in snapshot():
            sample = snapshot()
            del sample[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(sample)

    def test_invalid_snapshot_or_metadata(self):
        for sample in (None, [], dict(snapshot(), role="Slider"), snapshot(low=2, high=1),
                       snapshot(0, 0, 0), dict(snapshot(), valueText=0),
                       dict(snapshot(), accessibleValueText=None), dict(snapshot(), value=None)):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                validate(sample)
        for field in ("valueNow", "accessibleValueNow", "valueMin", "valueMax"):
            for wrong in (True, False, math.inf, -math.inf, math.nan, "0", 10**400):
                with self.subTest(field=field, wrong=wrong), self.assertRaises(ValueError):
                    validate(dict(snapshot("0", 0, 0), **{field: wrong}))

    def test_committed_text_is_distinct_from_range_and_display_text(self):
        sample = dict(snapshot("6", 6, 6, 3, 7), value="6", accessibleValueText="6",
                      label="Pending", selection={"display": "6x"})
        before = copy.deepcopy(sample)
        self.assertEqual(validate(sample), "numeric")
        self.assertEqual(sample, before)
        with self.assertRaises(ValueError):
            validate(dict(sample, accessibleValueText="Pending"))


if __name__ == "__main__":
    unittest.main()
