"""Compare settled inline popovers with the pinned explicit Fluent themes."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == len(state["boxes"]) in (2, 3)
    expanded = [n["attrs"]["expanded"] for n in state["ax"] if n["name"] == "View details"]
    assert len(expanded) == 1
    check("expanded", [n["expanded"] for n in controls if n["label"] == "View details"], expanded)


if __name__ == "__main__":
    verify("surface-popover", "Inline", 8, {"Button": "button", "Radio": "radio", "Group": "group"},
           inspect, advance_ms=550, example="popovers")
