"""Check the TagPicker field, both editors, disclosure and selected tags."""
from spacing_matrix import verify
from visual_matrix import static_template_order

FIELDS = [size + " " + appearance for size in ("medium", "large", "extra-large")
          for appearance in ("outline", "underline", "filled-lighter")]
NAMES = [name + suffix for name in FIELDS
         for suffix in ["", "-editor", "-arrow", "-icon", *(["-Ada", "-Ben"] if name.endswith("lighter") else [])]]


def parts(nodes):
    tree = static_template_order(nodes)
    # Selected groups also expose an aria-hidden focus boundary.
    shells = [n for n in tree if n["role"] == "Generic" and not n["accessibilityHidden"]]
    boundaries = [n for n in tree if n["role"] == "Generic" and n["accessibilityHidden"]]
    tags = iter(n for n in tree if n["role"] == "Option")
    found = {}
    for name, shell in zip(FIELDS, shells, strict=True):
        editor, = [n for n in tree if n["role"] in ("EditableComboBox", "ComboBox") and n["label"] == name]
        index, = [i for i, n in enumerate(tree) if n["role"] == "Button" and n["label"] == "Open " + name]
        assert editor["role"] == ("ComboBox" if name.endswith("underline") else "EditableComboBox")
        assert shell["template"] < editor["template"] < tree[index]["template"]
        assert tree[index + 1]["template"] == tree[index]["template"] + 1
        found[name] = shell
        found[name + "-editor"] = editor
        found[name + "-arrow"] = tree[index]
        found[name + "-icon"] = tree[index + 1]
        if name.endswith("lighter"):
            boundary = boundaries.pop(0)
            assert boundary["elementId"] == editor["elementId"] + "-tags"
            assert shell["template"] < boundary["template"] < editor["template"]
            for label in ("Ada", "Ben"):
                tag = next(tags)
                assert tag["label"] == label and boundary["template"] < tag["template"] < editor["template"]
                found[name + "-" + label] = tag
    assert not boundaries and next(tags, None) is None and list(found) == NAMES
    return found


if __name__ == "__main__":
    verify("tag-picker", "picker-spacing", "examples/tag-picker/src/Spacing.rv", (980, 324),
           NAMES, parts, extra_modes=("compact", "compact-rtl"))
