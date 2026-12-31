"""Score section layout, including RTL, in a stationary drawer with theme overrides."""
from spacing_matrix import verify


NAMES = ["Back", "Report", "Close", "Content", "Save", "Cancel", "Standalone"]


def parts(nodes):
    # Each measured element has a single direct text child. The child's line
    # box can be smaller than its container, especially in the standalone body.
    found = {}
    for index, node in enumerate(nodes):
        name = node["text"]
        if name not in NAMES:
            continue
        assert index and node["type"] == "text" and name not in found
        parent = nodes[index - 1]
        assert parent["type"] == ("h2" if name == "Report" else "div")
        assert parent["template"] + 1 == node["template"]
        found[name] = parent
    assert set(found) == set(NAMES)
    return found


def probes(row):
    if row["name"] == "Standalone":
        x, y, w, h = row["box"]
        return [(x + w / 2, y + h - 4)]
    return []


if __name__ == "__main__":
    verify("drawers", "drawer-spacing", "examples/drawers/src/Spacing.rv", (360, 452), NAMES, parts, probes)
