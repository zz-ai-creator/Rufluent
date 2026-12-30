"""Check the reference sampling contract without a renderer."""
import unittest
from nav_hover import check_reference, NAMES


def samples():
    result = []
    for i in range(16):
        move, phase = divmod(i - 1, 3)
        rows = []
        active = []
        for n, name in enumerate(NAMES):
            color = 0
            if i and n in (move-1, move):
                active.append([n, 100])
                color = phase if n == move else 2-phase
            rows.append(dict(name=name, tag="button" if n < 2 else "a", box=[20, 20+40*n, 100, 40],
                             dir="ltr" if n < 2 else "rtl", href=[None, None, "#apps", "#settings"][n],
                             current=[None, "page", None, "false"][n], duration="0.1s",
                             timing="cubic-bezier(0, 0, 1, 1)", color=str(color)))
        point = [40, 30+40*move] if move < 4 else [4, 4]
        result.append(dict(point=point if i else None, ms=50*phase if i else 0,
                           active=active, rows=rows, hashes=["idle"]*5))
    return result


class HoverReferenceTests(unittest.TestCase):
    def test_two_overlapping_transitions(self):
        check_reference(samples())

    def test_missing_outgoing_row(self):
        states = samples()
        states[5]["active"].pop(0)
        self.assertRaises(AssertionError, check_reference, states)

    def test_midpoint_already_at_target(self):
        states = samples()
        states[8]["rows"][2]["color"] = states[9]["rows"][2]["color"]
        self.assertRaises(AssertionError, check_reference, states)

    def test_move_misses_link(self):
        states = samples()
        states[10]["point"] = [4, 4]
        self.assertRaises(AssertionError, check_reference, states)
