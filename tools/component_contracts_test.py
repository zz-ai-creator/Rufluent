"""Check the public contract index and reject incomplete compiler exports."""
import json
import unittest

import component_contracts as contracts


class ContractsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        docs = contracts.ROOT/"docs"
        cls.catalog = json.loads((docs/"catalog.json").read_bytes())
        cls.components = json.loads((docs/cls.catalog["contracts"]).read_bytes())["components"]

    def test_exports_and_guides(self):
        self.assertEqual(self.components.keys(), self.catalog["templateReferences"].keys())
        usage = json.loads((contracts.ROOT/"tools/component_usage.json").read_bytes())
        self.assertEqual({name: c["usage"] for name, c in self.components.items() if "usage" in c}, usage)
        for name in contracts.GUIDES:
            guide = usage[name]
            self.assertIn(guide["example"], self.catalog["templateReferences"][name]["examples"])
            example = (contracts.ROOT/guide["example"]).read_text(encoding="utf-8")
            self.assertRegex(example, rf"<{name}\b")

    def test_required_input_and_optional_value(self):
        dropdown = self.components["RDropdown"]
        self.assertEqual(dropdown["inputs"]["ariaLabel"], dict(required=True, type="String"))
        self.assertEqual(dropdown["inputs"]["selectedOptions"], dict(required=False, type="Vec<String>"))
        self.assertEqual(dropdown["events"]["optionSelect"]["arguments"], ["String", "Vec<String>"])
        self.assertEqual(self.components["RMenu"]["inputs"]["checkedValues"]["type"], "Vec<(String, String)>")

    def test_forwarded_event_and_native_fallthrough(self):
        self.assertEqual(self.components["RNavItem"]["events"]["click"],
                         dict(arguments=["PointerEvent"], eventObjectIndex=0))
        self.assertNotIn("click", self.components["RButton"]["events"])
        self.assertIn("icon", self.components["RButton"]["slots"])
        self.assertEqual(self.components["RSearchBox"]["models"], ["modelValue"])
        self.assertEqual(self.components["RSearchBox"]["events"]["update:modelValue"]["arguments"], ["String"])
        self.assertEqual(self.components["RCheckbox"]["events"]["updateChecked"]["arguments"], ["bool"])

    def test_wrong_event_object_or_missing_arguments(self):
        abi = dict(version=1, inputs={}, events={"click": ["String"]},
                   eventObjects={"click": [0, "PointerEvent"]}, handlerArguments={"click": ["String"]})
        api = dict(props={}, models={}, emits={"click": ["String"]}, slots=[], rustAbi=abi)
        with self.assertRaisesRegex(ValueError, "event object"):
            contracts.contract(api)
        abi["handlerArguments"] = {}
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            contracts.contract(api)

    def test_stale_example_or_token(self):
        guide = self.components["RButton"]["usage"]
        refs = self.catalog["templateReferences"]["RButton"]
        with self.assertRaisesRegex(ValueError, "Example"):
            contracts.validate_usage("RButton", guide | {"example": "missing.rv"}, refs, set(), set())
        with self.assertRaisesRegex(ValueError, "unused token"):
            contracts.validate_usage("RButton", guide, refs, set(guide["tokens"]), set())


if __name__ == "__main__":
    unittest.main()
