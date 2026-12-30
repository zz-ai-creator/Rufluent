"""Exercise the narrow dropdown checks without starting a host."""
import unittest

from dropdown_narrow import compare_tree


def fixture():
    def node(x, y, width, height, **values):
        return dict(template=len(nodes), role=None, focused=False,
                    layoutBounds=dict(x=x, y=y, width=width, height=height)) | values

    nodes = []
    control = dict(label="Language 96", value="English (system language)",
                   focused=True, expanded=True, active="Auto",
                   root=[640, 0, 96, 32], button=[640, 0, 96, 32],
                   caption=[653, 6, 48, 20], arrow=[705, 6, 20, 20])
    popup = dict(box=[486, 34, 250, 74], options=[
        dict(label=control["value"], selected=True, box=[490, 38, 242, 32]),
        dict(label="Auto", selected=False, box=[490, 72, 242, 32])])
    nodes.append(node(*control["root"]))
    nodes.append(node(*control["button"], role="ComboBox", label=control["label"],
                      value=control["value"], expanded=True, focused=True,
                      controls="menu", activeDescendant="menu-auto"))
    nodes.append(node(*control["caption"], text=control["value"]))
    nodes.append(node(*control["arrow"]))
    nodes.append(node(*popup["box"], role="ListBox"))
    for option in popup["options"]:
        nodes.append(node(*option["box"], role="Option",
                          label=option["label"], selected=option["selected"]))
    return nodes, dict(controls=[control], listbox=popup)


class NarrowTest(unittest.TestCase):
    def test_selection_is_independent_of_active_option(self):
        tree, state = fixture()
        issues = []
        errors = compare_tree(tree, state, 13, issues)
        self.assertEqual(issues, [])
        self.assertEqual(max(errors.values()), 0)
        tree[1].update(activeDescendant="menu-system", value="English…")
        tree[-1]["selected"] = True
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues],
                         ["Language 96 value", "Language 96 active", "options"])

    def test_popup_must_stay_inside_even_with_subpixel_rounding(self):
        tree, state = fixture()
        tree[4]["layoutBounds"]["x"] += 0.4
        issues = []
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues], ["viewport fit"])

    def test_arrow_containment_is_independent_of_reference_box(self):
        tree, state = fixture()
        state["controls"][0]["arrow"][0] = 717
        tree[3]["layoutBounds"]["x"] = 717
        issues = []
        compare_tree(tree, state, 13, issues)
        self.assertEqual([i[0] for i in issues], ["Language 96 arrow containment"])


if __name__ == "__main__":
    unittest.main()
