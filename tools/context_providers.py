"""Verify skeleton, avatar and breadcrumb context scopes on the Rust renderer."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [4, 2, 3]
    labels = [box["label"] for box in state["boxes"]]
    assert labels == ["Toggle size", "", "", "", "", "AL", "GH", "Reports", "Quarter", "Summary", "After"]
    targets = {i: dict(control_name=label) for i, label in enumerate(labels) if label}
    for i, name in enumerate(("first", "nested", "fixed", "last"), 1):
        targets[i] = dict(label=f"skeleton-{i}", element_id=f"shape-{name}")
    targets[5] = dict(control_name="Ada Lovelace")
    targets[6] = dict(control_name="Grace Hopper")
    return targets


if __name__ == "__main__":
    verify("context-providers", "App", 12, {"Button": "button", "Image": "image"},
           inspect, advance_ms=64, panel_text=True)
