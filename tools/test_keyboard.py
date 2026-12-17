"""Regression checks for keyboard comparison semantics."""
import unittest

from keyboard import matches, scenarios


class KeyboardTests(unittest.TestCase):
    def test_history(self):
        trace = [{"key": key, "value": value, "events": ["[a]", "[]", "[a]"][:i]}
                 for i, (key, value) in enumerate(zip(["a", "Control+z", "Control+y"],
                                                      ["a", "", "a"]), 1)]
        steps = dict(scenarios("input", trace))
        self.assertEqual(steps["value"][4], {"assertVisible":"Value[]"})
        self.assertEqual(steps["events"][-1], {"assertVisible":"Events [a] [] [a]"})
        events = [dict(name="update:modelValue", args=[s["value"]], key="", site=1, sequence=i)
                  for i, s in enumerate(trace, 1)]
        self.assertTrue(matches("input", trace, events))
        self.assertFalse(matches("input", trace, events + events[-1:]))
        self.assertFalse(matches("input", trace, events[:1] + events[2:]))
        events[-1]["sequence"] = 2
        self.assertFalse(matches("input", trace, events))

    def test_select(self):
        trace = [dict(key="Space", value="Auto", events=[], open=True),
                 dict(key="Escape", value="Auto", events=[], open=False)]
        steps = dict(scenarios("select", trace))
        self.assertEqual(steps["open"][1], {"assertVisible":"Automatic"})
        self.assertEqual(steps["open"][-1], {"assertHidden":"Automatic"})
        self.assertTrue(matches("select", trace, []))
        trace.append(dict(key="ArrowDown", value="Manual", events=["Manual"], open=False))
        events = [dict(name=name, args=["Manual"], key="", site=3, sequence=i)
                  for i, name in enumerate(["update:modelValue", "change"],1)]
        self.assertTrue(matches("select", trace, events))
        self.assertFalse(matches("select", trace, events[::-1]))

    def test_button_payload(self):
        trace = [dict(key="Enter", events=["Save"])]
        event = dict(name="pressed", args=["Save"], site=1, key="", sequence=1)
        self.assertTrue(matches("button", trace, [event]))
        self.assertFalse(matches("button", trace, [dict(event,args=["Send"])]))


if __name__ == "__main__":
    unittest.main()
