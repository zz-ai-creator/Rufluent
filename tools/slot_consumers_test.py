"""Guard lexical slot ownership and the distinction between inputs and content."""
import re
import unittest

from slot_consumers import ROOT, Template, collect


class ConsumerBindings(unittest.TestCase):
    def test_review_matches_unexercised_literal_bindings(self):
        rows = collect(ROOT)
        self.assertEqual(len(rows), 100)
        self.assertEqual(len({(r["component"], r["kind"], r["name"]) for r in rows}), 100)
        for row in rows:
            with self.subTest(component=row["component"], field=row["name"]):
                self.assertTrue(any(c["file"].startswith("examples/") for c in row["consumers"]))
        missing = sorted(f"{item['component']}.{item['name']}" for item in rows
                         if not item['consumers'])
        doc = (ROOT / "docs/slot-review.zh-CN.md").read_text(encoding="utf-8")
        section = doc.split("## 同名字段的消费范围", 1)[1]
        self.assertEqual(sorted(re.findall(r"`(R\w+\.\w+)`", section)), missing)
        types = [item["input"]["type"] for item in rows if item["kind"] == "input"]
        self.assertCountEqual(types, ["String"] * 18 + ["bool"])

    def test_nearest_parent_and_case(self):
        markup = """<template>
<RCard><template #floatingAction>
  <RButton><template #icon><input disabled/></template></RButton>
</template></RCard>
</template>"""
        t = Template(markup)
        self.assertEqual(t.bindings, {
            ("RCard", "slot", "floatingAction"): [2],
            ("RButton", "slot", "icon"): [3],
        })

    def test_exclude_literals_comments_and_styles(self):
        markup = """<template><!-- <RCard action/> -->
<RField :validation-message="size > 0 ? '#icon' : ''" v-bind:label="label"/>
</template><script lang="rust">let s = "<RButton #icon/>";</script>
<style>.selector { content: '<RCard action/>'; }</style>"""
        self.assertEqual(Template(markup).bindings, {
            ("RField", "input", "validationMessage"): [2],
            ("RField", "input", "label"): [2],
        })

    def test_slot_is_not_an_input(self):
        t = Template('<RListItem checkmark><template v-slot:checkmark/></RListItem>')
        self.assertEqual(t.bindings, {
            ("RListItem", "slot", "checkmark"): [1],
            ("RListItem", "input", "checkmark"): [1],
        })

    def test_outlets_include_alternative_paths(self):
        t = Template('<div><slot name="sortIcon"/><slot name="sortIcon"><slot/></slot></div>')
        self.assertEqual(t.outlets, {"sortIcon": [1, 1], "default": [1]})

    def test_attribute_case_and_missing_closer(self):
        self.assertEqual(Template('<RButton #Icon/>').bindings, {("RButton", "slot", "Icon"): [1]})
        for broken in ("<RButton><div></RButton>", "<RButton>"):
            with self.assertRaises(ValueError):
                Template(broken)


if __name__ == "__main__":
    unittest.main()
