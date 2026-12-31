"""Unit tests for the offline slot inventory, using only in-memory text."""
import unittest

from slot_inventory import forwarding_candidates, resolve_slots, slot_names


class SlotInventoryTest(unittest.TestCase):
    def test_public_props_can_refer_to_package_local_slots(self):
        docs = {"Item": "declare type ItemSlots = {\n    icon?: Slot<'div'>;\n};",
                "Child": "export declare type ChildProps = ItemProps & {};",
                "Alias": "export declare type AliasProps = ComponentProps<Partial<ItemSlots>>;",
                "Plain": "export declare type PlainProps = Omit<ChildProps, 'icon' | 'color'>;",
                "Icon": "export declare type IconProps = Omit<ComponentProps<Pick<ItemSlots, 'icon'>>, 'color'>;"}
        for name in ("Child", "Alias", "Icon"):
            self.assertEqual(resolve_slots(name, docs), ("Item", {"icon"}))
        self.assertEqual(resolve_slots("Plain", docs), ("Item", set()))

    def test_no_slot_proof_for_trigger_or_cycle(self):
        docs = {"Trigger": "export declare type TriggerProps = TriggerPropsBase<Child>;",
                "Foo": "export declare type FooProps = BarProps;",
                "Bar": "export declare type BarProps = FooProps;"}
        self.assertEqual(resolve_slots("Trigger", docs), (None, set()))
        with self.assertRaisesRegex(ValueError, "Cyclic props"):
            resolve_slots("Foo", docs)

    def test_nested_same_name_does_not_prove_root_forwarding(self):
        contracts = {"RInner": {"slots": ["icon"]}}
        self.assertIsNone(forwarding_candidates("<template><div><RInner/></div></template>",
                                                contracts, {"icon"}))
        self.assertEqual(forwarding_candidates("<template>\n  <RInner/>\n</template>", contracts,
                                               {"icon", "aside"}),
                         {"component": "RInner", "slots": ["icon"]})

    def test_ignore_state_fields_comments_and_nested_properties(self):
        docs = {"Item": """export declare type ItemSlots = {
    root: Slot<'div'>;
    /**
    fake: Slot<'div'>;
    */
    hidden: boolean;
    icon?: Slot<{
        label: string;
    }>;
};"""}
        self.assertEqual(slot_names("Item", docs), {"root", "icon"})

    def test_inheritance_alias_and_pick(self):
        docs = {
            "Entry": "export declare type EntrySlots = {\n    icon?: Slot<'span'>;\n};",
            "Alias": "export declare type AliasSlots = EntrySlots;",
            "Row": "export declare type RowSlots = AliasSlots & {\n    aside?: Slot<'div'>;\n};",
            "List": "export declare type ListSlots = Pick<RowSlots, 'aside'> & {\n    title: Slot<'div'>;\n};",
        }
        self.assertEqual(slot_names("Row", docs), {"icon", "aside"})
        self.assertEqual(slot_names("List", docs), {"title", "aside"})

    def test_unsupported_sources_are_not_reported_as_empty(self):
        for body in ["TestSlots;", "UnknownSlots;", "Pick<EmptySlots, 'icon'>;",
                     "{\n    text: string;\n};", "{\n    icon: Slot<'div'>;"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                slot_names("Test", {"Test": "export declare type TestSlots = " + body,
                                    "Empty": "export declare type EmptySlots = {};"})
