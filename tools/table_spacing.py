"""Score table and data grid cells, sort controls and their indicator slots."""
from spacing_matrix import verify
from visual_matrix import static_template_order


CELLS = ["File", "Owner", "Notes", "Ada", "Title", "Date", "Plan", "Today"]
NAMES = [name + s for name in CELLS
         for s in (("", "-button", "-icon") if name in ("File", "Title") else ("",))]


def parts(nodes):
    tree = static_template_order(nodes)
    indices = [i for i, n in enumerate(tree) if n["role"] in ("ColumnHeader", "Cell", "GridCell")]
    assert len(indices) == len(CELLS)
    parts = {}
    for i, name in enumerate(CELLS):
        cell = tree[indices[i]:indices[i + 1] if i + 1 < len(indices) else None]
        assert any(n["label"] == name for n in cell)
        parts[name] = cell[0]
        if name in ("File", "Title"):
            button, = [n for n in cell if n["role"] == "Button"]
            parts[name + "-button"] = button
            assert cell[-2]["type"] == "span" and cell[-1]["type"] == "div"
            parts[name + "-icon"] = cell[-2]
    return parts


if __name__ == "__main__":
    verify("tables", "table-spacing", "examples/tables/src/Spacing.rv", (560, 280), NAMES, parts)
