"""Unit tests for the offline slot inventory, using only in-memory text."""
import unittest

from slot_inventory import slot_names


class SlotInventoryTest(unittest.TestCase):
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
