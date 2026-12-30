"""Compare form control type, including field hints and both link roles."""
from type_matrix import compare, pair_boxes


def boxes(elements):
    # Field and hint wrappers precede their labelled children in the tree.
    pairs = [("Label", "Format", -2), ("Select", "Format"),
             ("", "Choose one", -1), ("Select", "Small"), ("Select", "Large")]
    for i in range(3):
        pairs.extend([("ComboBox", f"People {i}", -1), ("ComboBox", f"People {i}")])
    pairs.extend([("Link", "Help"), ("Button", "Details")])
    return pair_boxes(elements, pairs)


def run():
    roles = (["fui-Field", "select", "fui-Field__hint", "select", "select"]
             + ["fui-TagPickerControl", "fui-TagPickerButton"] * 3 + ["fui-Link"] * 2)
    return compare("fields", "form-type", (628, 430), roles, boxes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
