"""Compare tree layout rows and isolate indentation from other spacing tokens."""
from spacing_matrix import verify
from visual_matrix import static_template_order

NAMES = ["People", "Ada", "Ben", "Projects", "Files", "Archive",
         "Library", "Art", "Design", "Cleo", "Catalog"]


def parts(nodes):
    tree = static_template_order(nodes)
    items = [i for i, node in enumerate(tree) if node["role"] == "TreeItem"]
    assert len(items) == len(NAMES)
    result = {}
    for name, i, end in zip(NAMES, items, items[1:] + [len(tree)], strict=True):
        row = tree[i + 1]
        assert row["type"] == "div"
        labels = [n["label"] for n in tree[i + 1:end] if n["type"] == "text"]
        assert labels[0] == name and tree[i]["label"] == " ".join(labels)
        result[name] = row
    return result


if __name__ == "__main__":
    verify("tree", "tree-spacing", "examples/tree/src/Spacing.rv", (720, 396), NAMES, parts,
           extra_modes=("levels", "levels-rtl"))
