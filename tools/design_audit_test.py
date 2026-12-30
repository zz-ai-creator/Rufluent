"""Exercise public picker contracts without compiling components or writing fixture files."""
import unittest
from unittest.mock import patch

import design_audit as audit


class PickerContracts(unittest.TestCase):
    def inspect(self, name, changes=()):
        source = audit.kit / audit.exports[name]
        body = source.read_text(encoding="utf-8")
        for old, new in changes:
            self.assertIn(old, body)
            body = body.replace(old, new, 1)
        with patch.object(audit.Path, "read_text", return_value=body), \
             patch.multiple(audit, errors=[], listeners=0, component_listeners=0):
            audit.inspect(source, name)
            return audit.errors

    def test_popup_arrows_use_the_measured_edge(self):
        source = (audit.kit / "src/arrow.rs").read_text(encoding="utf-8")
        self.assertTrue(audit.measured_arrow(source))
        for old in ("tip.computed_style()?.width?", "client, edge", "offset_width()?, edge"):
            with self.subTest(old=old):
                self.assertFalse(audit.measured_arrow(source.replace(old, "8.46875")))
        for name in ("RPopover", "RTooltip", "RInfoButton"):
            with self.subTest(name=name):
                self.assertEqual(self.inspect(name), [])
                self.assertTrue(self.inspect(name, [("crate::arrow::watch(", "local(")]))

    def test_native_roots(self):
        for name in ("RTagPickerInput", "RCombobox"):
            with self.subTest(name=name):
                self.assertEqual(self.inspect(name), [])

    def test_only_the_owning_panel_can_finish_an_exit(self):
        for name in ("RAccordionPanel", "RTree"):
            with self.subTest(name=name):
                self.assertEqual(self.inspect(name), [])
                self.assertTrue(self.inspect(name, [("@animationend.self", "@animationend")]))
                self.assertTrue(self.inspect(name, [(":inert=", "data-skip=")]))

    def test_step_changes_use_the_bound_editor(self):
        self.assertEqual(self.inspect("RSpinButton"), [])
        self.assertTrue(self.inspect("RSpinButton", [(':value.prop="display"', ':value="display"')]))

    def test_editor_must_be_the_only_root(self):
        wrapper = [("<input ", '<span class="inputSlot"><input '), ("/>", "/></span>")]
        for changes in (wrapper, [("/>", "/><input/>")], [("/>", "/><span/>")]):
            with self.subTest(changes=changes):
                self.assertTrue(self.inspect("RTagPickerInput", changes))

    def test_editor_semantics_belong_to_the_input(self):
        for field in ("type", "role", ":id", ":value", ":aria-label", ":aria-expanded",
                      ":aria-controls", ":aria-activedescendant", "@input"):
            with self.subTest(field=field):
                self.assertTrue(self.inspect("RTagPickerInput", [(field+"=", "data-other=")]))
        for old, new in (('type="text"', 'type="search"'), (':id="picker_editor"', ':id="box_active"'),
                         ('role="combobox"', 'role="combobox" role="presentation"'),
                         (':aria-label=', 'aria-label="duplicate" :aria-label=')):
            with self.subTest(change=new):
                self.assertTrue(self.inspect("RTagPickerInput", [(old, new)]))

    def test_combobox_controls_the_native_value_and_owns_focus(self):
        for old, new in ((':value.prop="caption"', ':value="caption"'),
                         (':value.prop="caption"', ':value.prop="editor_id"'),
                         (':value.prop="caption"', ':value.prop="caption" value="other"'),
                         ('event.target().value', 'event.target().label'),
                         ('@focusout=', 'data-other='), ('related_target()', 'target()'),
                         ('root.contains(', 'root.matches('), ('@blur=', 'data-other=')):
            with self.subTest(change=new):
                self.assertTrue(self.inspect("RCombobox", [(old, new)]))

    def test_delayed_selection_workaround_is_rejected(self):
        for snippet in ('tasks.after_frame("combobox-selection", move |_| {});',
                        'let initial_range = field.selection();',
                        'field.set_selection_range(end, end, direction);'):
            with self.subTest(snippet=snippet):
                self.assertTrue(self.inspect("RCombobox", [("</script>", snippet+"\n</script>")]))


if __name__ == "__main__":
    unittest.main()
