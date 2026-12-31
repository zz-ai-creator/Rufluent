"""Match tag roots, split buttons, slotted content and dismiss buttons in template order."""
from spacing_matrix import verify
from visual_matrix import static_template_order

PARTS = ("Plain", "Clear", "Clear-dismiss", "Icon", "Icon-tile", "Media", "Media-tile", "Media-dismiss",
         "Open", "Open-primary", "Open-tile", "Split", "Split-primary", "Split-tile")
NAMES = [f"{size} {part}" for size in "MSX" for part in PARTS] + ["Details", "Details-dismiss"]


def parts(nodes):
    tree = static_template_order(nodes)
    found = {}
    for name in NAMES:
        if "-" in name:
            continue
        label, = [i for i, n in enumerate(tree) if n["label"] == name and n["type"] == "span"]
        tile = name + "-tile" in NAMES
        primary = label - 2 - int(tile)
        if tile and tree[primary - 1]["type"] != "div":
            primary -= 1
        assert tree[primary - 1]["type"] == "div"
        assert tree[primary]["type"] == ("span" if name.endswith(("Plain", "Icon")) else "button")
        if name + "-primary" in NAMES:
            assert tree[primary]["type"] == "button" and tree[primary - 1]["type"] == "div"
            found[name] = tree[primary - 1]
            found[name + "-primary"] = tree[primary]
        else:
            found[name] = tree[primary]
        if tile:
            found[name + "-tile"] = tree[label - 2]
        if name + "-dismiss" in NAMES:
            found[name + "-dismiss"] = tree[label + 1 + int(name == "Details")]
    assert list(found) == NAMES
    return found


if __name__ == "__main__":
    verify("tags", "tag-spacing", "examples/tags/src/Spacing.rv", (852, 240), NAMES, parts)
