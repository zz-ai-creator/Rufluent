"""Verify nested tree providers and the row boxes, including the disclosure area."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == 5
    assert [box["label"] for box in state["boxes"]] == ["Change tree", "Projects", "Reports", "Files", "After"]
    return {i: dict(element_id=name) for i, name in enumerate(("projects-row", "reports-row", "files-row"), 1)}


if __name__ == "__main__":
    verify("tree-context", "TreeScopes", 8, {"Button": "button", "Radio": "radio", "Group": "group"}, inspect)
