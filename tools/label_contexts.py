"""Compare message and menu group label references against recorded Fluent states."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [2, 2] and len(state["boxes"]) == 5
    for group, (ref, child) in zip(("notice", "commands"), state["labels"], strict=True):
        assert ref == child
        actual = [n["labelledBy"] for n in controls if n["elementId"] == group]
        check(group + " labelledBy", actual, [ref])
        check(group + " IDs", sum(n["elementId"] == child for n in nodes), 1)


if __name__ == "__main__":
    verify("label-contexts", "Labels", 11, {"Button": "button", "Radio": "radio", "Group": "group"},
           inspect, advance_ms=64)
