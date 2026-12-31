"""Check message bar grid cells and both action buttons in source order."""
from spacing_matrix import verify
from visual_matrix import static_template_order


NAMES = ["0-bar", "0-icon", "0-body", "0-actions", "Open", "Sync",
         "1-bar", "1-icon", "1-body", "1-actions", "Review", "Retry",
         "2-bar", "2-icon", "2-body", "3-bar", "3-body"]


def parts(nodes):
    tree = static_template_order(nodes)
    groups = [i for i, node in enumerate(tree) if node["role"] == "Group"]
    assert len(groups) == 4
    result = {}
    for i, start in enumerate(groups):
        end = groups[i + 1] if i + 1 < len(groups) else len(tree)
        row = tree[start:end]
        result[f"{i}-bar"] = row[0]
        if i != 3:
            # The inspect tree represents an inline SVG as a div inside the icon slot.
            assert row[1]["type"] == row[2]["type"] == "div"
            assert row[1]["layoutBounds"] == row[2]["layoutBounds"]
            result[f"{i}-icon"] = row[1]
        body = 3 if i != 3 else 1
        assert row[body]["type"] == "div" and row[body + 1]["type"] == "text"
        result[f"{i}-body"] = row[body]
        buttons = [j for j, item in enumerate(row) if item["role"] == "Button"]
        if i < 2:
            assert len(buttons) == 2 and row[buttons[0] - 1]["type"] == "div"
            result[f"{i}-actions"] = row[buttons[0] - 1]
            for j in buttons:
                result[row[j]["label"]] = row[j]
        else:
            assert not buttons
    assert list(result) == NAMES
    return result


if __name__ == "__main__":
    verify("messages", "message-spacing", "examples/messages/src/Spacing.rv", (560, 376), NAMES, parts)
