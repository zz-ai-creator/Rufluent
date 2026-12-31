"""Compare selectable rows including the invisible input and both table columns."""
from spacing_matrix import verify
from visual_matrix import static_template_order


ROWS = ["list", "tree", "person", "table-check", "table-radio", "grid-check", "grid-radio"]
TEXT = ["Amber", "Draft", "Ada", "Notes", "Invoices", "Tasks", "Tasks"]
ROLES = ["Option", "TreeItem", "TreeItem", "Row", "Row", "Row", "Row"]
NAMES = [name + suffix for i, name in enumerate(ROWS)
         for suffix in ["", "-root", "-input", "-indicator"] + (["-selection", "-content"] if i >= 3 else [])]


def parts(nodes):
    tree = static_template_order(nodes)
    starts = [i for i, n in enumerate(tree) if n["role"] in ROLES]
    assert len(starts) == len(ROWS)
    result = {}
    for i, name in enumerate(ROWS):
        row = tree[starts[i]:starts[i + 1] if i + 1 < len(starts) else None]
        assert row[0]["role"] == ROLES[i]
        assert any(n["label"] == TEXT[i] and n["type"] in ("span", "text") for n in row)
        index, = [j for j, n in enumerate(row) if n["role"] in ("Checkbox", "Radio")]
        assert row[index]["role"] == ("Radio" if i in (2, 4, 6) else "Checkbox")
        assert row[index]["checked"] is False
        assert row[index - 1]["type"] == "span" and row[index + 1]["type"] == "div"
        result[name] = row[0]
        result[name + "-root"] = row[index - 1]
        result[name + "-input"] = row[index]
        result[name + "-indicator"] = row[index + 1]
        if i >= 3:
            a, b = [j for j, n in enumerate(row) if n["role"] == ("Cell" if i < 5 else "GridCell")]
            assert a < index < b
            result[name + "-selection"] = row[a]
            result[name + "-content"] = row[b]
    return result


if __name__ == "__main__":
    verify("checkboxes", "selection-spacing", "examples/checkboxes/src/Selection.rv", (420, 480), NAMES, parts)
