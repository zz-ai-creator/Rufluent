"""Check the root, hit target, visible indicator and label of each choice."""
from spacing_matrix import verify
from visual_matrix import static_template_order


LABELS = ["Mail", "Reports", "Shared", "Flags", "Draft", "Published",
          "Sync", "Backups", "Compact", "Alerts", "Online", "Offline"]
ROLES = ["Checkbox"] * 4 + ["Radio"] * 2 + ["Switch"] * 6
CHECKED = [False, True, "mixed", True, False, True, False, True, True, False, True, False]
NAMES = [s + suffix for s in LABELS for suffix in ("", "-input", "-indicator", "-label")]


def parts(nodes):
    tree = static_template_order(nodes)
    controls = [i for i, node in enumerate(tree) if node["role"] in ROLES]
    result = {}
    for i, name, role, value in zip(controls, LABELS, ROLES, CHECKED, strict=True):
        control = tree[i]
        assert control["label"] == name and control["role"] == role and control["checked"] == value
        assert tree[i - 1]["type"] in ("span", "div") and tree[i + 1]["type"] == "div"
        label, = [node for node in tree[i + 2:i + 4] if node["role"] == "Label"]
        result[name] = tree[i - 1]
        result[name + "-input"] = control
        result[name + "-indicator"] = tree[i + 1]
        result[name + "-label"] = label
    return result


if __name__ == "__main__":
    verify("checkboxes", "choice-spacing", "examples/checkboxes/src/Spacing.rv", (692, 480), NAMES, parts)
