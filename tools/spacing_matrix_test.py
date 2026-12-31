import unittest

from spacing_matrix import switch_misses


def route(count=5):
    actions, results = [], []
    for i in range(count):
        if i:
            xy = [10, (i - 1) * 20]
            actions.extend([{"pointerDown": xy}, {"pointerUp": xy}])
            results.extend([{}, {}])
        actions.append({"tree": True})
        box = {"x": 10, "y": i * 20, "width": 32, "height": 18}
        results.append({"elements": [{"role": "Button", "label": "Next", "bounds": box}]})
    return actions, results


class SwitchTargets(unittest.TestCase):
    def test_extra_states_are_checked_before_restore(self):
        actions, results = route(7)
        results[9]["elements"] = []
        modes = ["standard", "custom", "custom-rtl", "standard-rtl", "level", "level-rtl", "restore"]
        self.assertEqual(switch_misses(actions, results, modes), [
            ["level", "switch-target", [10, 60], []]
        ])
        with self.assertRaises(AssertionError):
            switch_misses(*route(), modes)

    def test_clicks_use_the_previous_tree(self):
        self.assertEqual(switch_misses(*route()), [])

    def test_right_and_bottom_edges_are_exclusive(self):
        for xy in ([42, 20], [10, 38]):
            actions, results = route()
            actions[4:6] = [{"pointerDown": xy}, {"pointerUp": xy}]
            self.assertEqual(switch_misses(actions, results), [
                ["custom-rtl", "switch-target", xy, [results[3]["elements"][0]["bounds"]]]
            ])

    def test_missing_and_ambiguous_targets_remain_failures(self):
        actions, results = route()
        results[0]["elements"][0]["role"] = "Text"
        results[9]["elements"] *= 2
        misses = switch_misses(actions, results)
        self.assertEqual([(m[0], len(m[3])) for m in misses], [("custom", 0), ("restore", 2)])

    def test_malformed_click_or_missing_result_rejected(self):
        actions, results = route()
        with self.assertRaises(AssertionError):
            switch_misses(actions[:1] + actions[2:3] * 2 + actions[3:], results)
        with self.assertRaises(ValueError):
            switch_misses(actions, results[:-1])
