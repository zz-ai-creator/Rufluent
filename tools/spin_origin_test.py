"""Mutation controls for the grouped SpinButton browser observation."""
import copy
import unittest

from spin_origin import trace


def recorded():
    target = dict(button="Limit up", trusted=True, tag="svg", disabled=False)
    request = dict(type="request", trusted=True, name="Limit", value=5, origin=1)
    events = [
        dict(target, type="pointerdown", ms=0, pointerId=3),
        dict(target, type="mousedown", ms=0),
        dict(request, ms=0),
        dict(target, type="pointerup", ms=600, pointerId=3, disabled=True),
        dict(request, ms=717),
        dict(target, type="mouseleave", ms=1200, disabled=True, tag="BUTTON"),
    ]
    rows = []
    for key, offset, count in (("pointerDown", 3, 1), ("pointerUp", 4, 1),
                               ("advanceMs", 5, 2), ("pointerMove", 6, 2)):
        rows.append(dict(action={key: True}, offset=offset, label="Limit",
                         requests=[["Limit", "mousedown", 5, None]] * count))
    return dict(events=events, checkpoints=rows)


class OriginTest(unittest.TestCase):
    def test_late_callback_preserved(self):
        histories, delayed = trace(recorded())
        self.assertEqual(histories[-1], ([5], [5, 5]))
        self.assertEqual(delayed, [dict(step=2, origin=1, value=5, delayMs=117)])

    def test_reject_unrelated_events(self):
        for index, key, value in ((0, "trusted", False), (0, "disabled", True),
                                  (1, "button", "Limit down"), (3, "disabled", False),
                                  (3, "pointerId", 2), (3, "type", "pointercancel"),
                                  (4, "trusted", False), (4, "origin", 0), (4, "ms", 599),
                                  (4, "value", 3), (4, "name", "Rejected")):
            with self.subTest(index=index, key=key):
                data = recorded()
                data["events"][index][key] = value
                with self.assertRaises(AssertionError):
                    trace(data)

    def test_no_requests_after_exit(self):
        for kind in ("mouseleave", "mouseup"):
            with self.subTest(kind=kind):
                data = recorded()
                extra = dict(data["events"][-1], type=kind, ms=600)
                if kind == "mouseup":
                    data["events"][3]["disabled"] = extra["disabled"] = False
                data["events"].insert(4, extra)
                for row in data["checkpoints"][1:]:
                    row["offset"] += 1
                with self.assertRaises(AssertionError):
                    trace(data)

    def test_cannot_truncate(self):
        data = recorded()
        data["events"].append(copy.copy(data["events"][-1]))
        with self.assertRaises(AssertionError):
            trace(data)


if __name__ == "__main__":
    unittest.main()
