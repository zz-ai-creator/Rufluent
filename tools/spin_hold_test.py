"""The repeat probe must compare every intermediate request, even after a restart."""
import unittest

from spin_hold import compare_nested


class NestedHoldTest(unittest.TestCase):
    def sample(self, histories):
        actions, steps, rows = [], [], []
        for index, history in enumerate(histories):
            action = {"advanceMs": 4}
            actions.extend([action, {"inspect": "Rejected"}, {"tree": True}])
            requests = [["Rejected", "mousedown", n, None] for n in (3.25, 3.5)[:index+1]]
            rows.append(dict(action=action, requests=requests, value="3", now="3"))
            sem = dict(name="Rejected", role="SpinButton", value="3", valueNow=3)
            steps.extend([dict(ok=True, action="advanceMs"),
                          dict(ok=True, action="inspect", semantics=sem),
                          dict(ok=True, action="tree", elements=[dict(text=f"Trace {history}|end")])])
        data = dict(ok=True, behavior="rust", requiresVm=False, execution="rust-view", steps=steps)
        report = dict(execution="rust-view", issues=[], cases={})
        compare_nested("hold", (rows, actions, "fixture"), data, report)
        return report

    def test_intermediate_extra_request_cannot_be_hidden_by_equal_final_count(self):
        report = self.sample(["3.25,3.5,", "3.25,3.5,"])
        self.assertEqual([issue[:2] for issue in report["issues"]], [["hold", 0]])

    def test_equal_counts_do_not_hide_reversed_values(self):
        report = self.sample(["3.25,", "3.5,3.25,"])
        self.assertEqual([issue[:2] for issue in report["issues"]], [["hold", 1]])

    def test_full_match(self):
        report = self.sample(["3.25,", "3.25,3.5,"])
        self.assertEqual(report["cases"]["hold"]["counts"], [1, 2])
        self.assertEqual(report["issues"], [])
