"""Verify tab and swatch selection in independent provider scopes."""
from context_matrix import check_form_controls, verify


ROLES = {"Button": "button", "Radio": "radio", "Tab": "tab"}
LABELS = ("Change mode", "Home", "Notes", "Red", "Mint", "Blue", "After")


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [2, 3] and len(state["boxes"]) == len(LABELS)
    check_form_controls(state, controls, ROLES, check)
    for entry in state["ax"]:
        if entry["role"] == "tab":
            selected = [n["selected"] for n in controls if n["role"] == "Tab" and n["label"] == entry["name"]]
            check(entry["name"] + " selected", selected, [entry["attrs"].get("selected", False)])
    return {i: dict(label=name, control_name=name) for i, name in enumerate(LABELS)}


if __name__ == "__main__":
    verify("option-contexts", "Options", 23, ROLES, inspect, advance_ms=64, panel_text=True)
