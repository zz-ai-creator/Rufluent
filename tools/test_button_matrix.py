"""Protect measured button contracts independently of the remaining raster gates."""
import json
from pathlib import Path
import unittest


def report(component, source):
    return json.loads(Path(f"catalog/{component}-{source}.json").read_bytes())["cases"]


class ButtonMatrix(unittest.TestCase):
    def test_both_engines_replay_every_reference_case(self):
        for component in ("menu-button", "compound", "toggle", "split-button"):
            with self.subTest(component=component):
                web = report(component, "react")
                native = report(component, "quickjs")
                self.assertEqual(set(web), {"light-1", "light-2", "dark-1", "dark-2"})
                self.assertEqual(set(native), set(web))
                self.assertEqual(native, report(component, "v8"))

    def test_split_button_has_two_actions_and_one_separator(self):
        web = report("split-button", "react")
        for key, case in report("split-button", "quickjs").items():
            with self.subTest(key=key):
                self.assertEqual(case["commands"], ["Run", "Save"])
                self.assertEqual(case["steps"], 28)
                self.assertEqual([step["focus"] for step in web[key]["trace"]],
                                 ["Run", "Run", "More", "Copy", "Save", "More", "Copy", "More", "Small"])
                self.assertEqual(len(case["rows"]), 20)
                for action, trigger in zip(case["rows"][::2], case["rows"][1::2], strict=True):
                    self.assertIsNone(action["arrow"])
                    self.assertIsNotNone(trigger["arrow"])
                    self.assertLessEqual(max(action["edgeError"], trigger["edgeError"]), 1)
                    self.assertEqual(action["box"]["x"] + action["box"]["width"], trigger["box"]["x"])
                    self.assertEqual(*action["separator"])

    def test_toggle_controlled_and_local_updates(self):
        for key, case in report("toggle", "quickjs").items():
            with self.subTest(key=key):
                self.assertEqual(case["events"], [
                    ["pressed", "Bold"], ["update:checked", True],
                    ["pressed", "Italic"], ["update:checked", False],
                    ["pressed", "Fixed"], ["update:checked", True],
                    ["pressed", "Bold"], ["update:checked", False],
                ])
                fills = {}
                for mode, state in case["states"].items():
                    self.assertEqual(len(state["rows"]), 10)
                    fills[mode] = {}
                    for row in state["rows"]:
                        self.assertLessEqual(row["edgeError"], 1)
                        self.assertEqual(set(row["samples"]), {"border", "inner", "fill"})
                        for native, browser in row["samples"].values():
                            self.assertEqual(native, browser)
                        fills[mode][row["label"]] = row["samples"]["fill"][0]
                for label in ("Bold", "Italic"):
                    self.assertNotEqual(fills["rest"][label], fills["changed"][label])
                for label in ("Fixed", "Disabled"):
                    self.assertEqual(fills["rest"][label], fills["changed"][label])

    def test_compound_text_and_activation(self):
        web = report("compound", "react")
        for key, case in report("compound", "quickjs").items():
            self.assertEqual(case["events"], ["Create", "Import", "Create"])
            self.assertEqual(len(case["boxes"]), 8)
            for box in case["boxes"]:
                self.assertLessEqual(box["edgeError"], 1)
            for mode, state in case["states"].items():
                for row in web[key]["states"][mode]["rows"]:
                    for field, size, weight in (("label","size","weight"),("detail","detailSize","detailWeight")):
                        actual = state["styles"][row[field]]
                        self.assertEqual(actual["fontSize"], int(row[size].removesuffix("px")))
                        self.assertEqual(actual["fontWeight"], int(row[weight]))

    def test_menu_button_returns_focus_and_dispatches_once(self):
        for case in report("menu-button", "quickjs").values():
            self.assertEqual(case["commands"], ["Save"])
            self.assertEqual(case["steps"], 22)
            self.assertEqual(len(case["rows"]), 10)
            for row in case["rows"]:
                self.assertLessEqual(row["edgeError"], 1)
                for key in ("border", "fill"):
                    self.assertEqual(*row[key])


if __name__ == "__main__":
    unittest.main()
