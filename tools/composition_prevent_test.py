"""Guard native composition cancellation separately from Chrome event parity."""
import unittest

from composition_prevent import standard_issues


def blocked():
    # Shift+Left selected "l" backwards. The tree's caret is the active end.
    trace = [
        ["compositionstart", None, "l", None, True, "Bl", 1, 2, False, True],
        ["compositionend", None, "", None, False, "Bl", 1, 2, False, False],
    ]
    return trace, [["Bl", False, "l", 1] for _ in range(4)]


def cancelled():
    # The tree retains the committed selection until explicit cancellation.
    trace = [
        ["compositionstart", None, "l", None, True, "Bl", 1, 2, False, False],
        ["compositionupdate", None, "n", None, False, "Bl", 1, 2, False, False],
        ["beforeinput", "insertCompositionText", "n", True, False, "Bl", 1, 2, False, False],
        ["input", "insertCompositionText", "n", True, False, "Bn", 2, 2, False, False],
        ["compositionupdate", None, "ni", None, False, "Bn", 1, 2, False, False],
        ["beforeinput", "insertCompositionText", "ni", True, False, "Bn", 1, 2, False, False],
        ["input", "insertCompositionText", "ni", True, False, "Bni", 3, 3, False, False],
        ["compositionupdate", None, "", None, False, "Bni", 1, 3, False, False],
        ["beforeinput", "insertCompositionText", "", True, False, "Bni", 1, 3, False, False],
        ["input", "insertCompositionText", "", True, False, "B", 1, 1, False, False],
        ["compositionend", None, "", None, False, "B", 1, 1, False, False],
    ]
    states = [["Bl", False, "l", 1], ["Bn", True, "l", 1],
              ["Bni", True, "l", 1], ["B", False, "", 1]]
    return trace, states


class CompositionPreventTest(unittest.TestCase):
    def test_prevented_start_keeps_range(self):
        self.assertEqual(standard_issues("rangeCommit", "compositionstart", *blocked()), [])

    def test_cancel_after_two_preedits(self):
        self.assertEqual(standard_issues("rangeCancel", "none", *cancelled()), [])

    def test_blocked_session_must_end_exactly_once(self):
        (start, end), states = blocked()
        normal, _ = cancelled()
        for trace in ([start], [start, end, end], [start, normal[3], end],
                      [start, end, *normal[1:4]]):
            with self.subTest(events=[row[0] for row in trace]):
                self.assertTrue(standard_issues("rangeCommit", "compositionstart", trace, states))

    def test_blocked_event_fields(self):
        for event, column, change in (
            (0, 2, ""), (0, 4, False), (0, 8, True), (0, 9, False),
            (1, 2, None), (1, 2, "l"), (1, 4, True), (1, 5, "B"),
            (1, 6, 2), (1, 7, 1), (1, 9, True),
        ):
            with self.subTest(event=event, column=column, change=change):
                trace, states = blocked()
                trace[event][column] = change
                self.assertTrue(standard_issues("rangeCommit", "compositionstart", trace, states))

    def test_blocked_intermediate_and_final_trees(self):
        for stage in (1, 2, 3):
            for column, change in enumerate(("Bn", True, "", 2)):
                with self.subTest(stage=stage, column=column):
                    trace, states = blocked()
                    states[stage][column] = change
                    self.assertTrue(standard_issues("rangeCommit", "compositionstart", trace, states))

    def test_cancel_requires_complete_updates(self):
        trace, states = cancelled()
        for start, end in ((1, 2), (4, 7), (7, 8), (8, 9), (9, 10), (10, 11)):
            with self.subTest(missing=(start, end)):
                self.assertTrue(standard_issues("rangeCancel", "none", trace[:start] + trace[end:], states))

    def test_cancel_event_fields(self):
        for event, column, change in (
            (0, 4, False), (7, 4, True), (8, 4, True), (9, 4, True), (10, 4, True),
            (8, 2, None), (9, 2, None), (9, 3, False), (9, 1, "insertText"),
        ):
            with self.subTest(event=event, column=column, change=change):
                trace, states = cancelled()
                trace[event][column] = change
                self.assertTrue(standard_issues("rangeCancel", "none", trace, states))


if __name__ == "__main__":
    unittest.main()
