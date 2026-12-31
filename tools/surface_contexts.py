"""Verify drawer separators, dialog title references and action focus."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [1, 3] and len(state["boxes"]) == 6
    for group, (ref, child) in zip(("notice", "commands"), state["labels"], strict=True):
        assert ref == child
        actual = [n["labelledBy"] for n in controls if n["elementId"] == group]
        check(group + " labelledBy", actual, [ref])
        check(group + " IDs", sum(n["elementId"] == child for n in nodes), 1)
    # The browser records the two group boxes, then the drawer rows and button.
    assert [box["label"] for box in state["boxes"][1:3]] == ["notice", "commands"]
    return {
        3: dict(label="Header", element_id="drawer-heading-row", rule="bottom"),
        4: dict(label="Footer", element_id="drawer-action-row", rule="top"),
    }


if __name__ == "__main__":
    verify("surface-contexts", "Surfaces", 8,
           {"Button": "button", "Radio": "radio", "Group": "group"}, inspect)
