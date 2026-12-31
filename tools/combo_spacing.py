"""Score three control sizes and single- and multiple-selection option groups."""
from spacing_matrix import verify
from visual_matrix import static_template_order

NAMES = ["Color-small", "Color-medium", "Color-large", "Color choices", "Color group",
         "Amber", "Blue", "Other Color", "Coral", "City-small", "City-medium", "City-large",
         "City choices", "City group", "Bonn", "Oslo", "Other City", "Paris"]


def parts(nodes):
    tree = static_template_order(nodes)
    found = {}
    for i, n in enumerate(tree):
        if n["role"] in ("EditableComboBox", "ComboBox"):
            assert tree[i - 1]["type"] == "div"
            found[n["label"]] = tree[i - 1]
        elif n["role"] in ("ListBox", "Menu", "Group", "Option", "MenuItemCheckbox"):
            found[n["label"]] = n
    assert list(found) == NAMES, list(found)
    return found


if __name__ == "__main__":
    verify("comboboxes", "combo-spacing", "examples/comboboxes/src/Spacing.rv", (648, 528), NAMES, parts)
