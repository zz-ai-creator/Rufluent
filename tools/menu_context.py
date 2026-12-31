"""Verify nested command scopes, disabled items and the activation history."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == 3 and len(state["boxes"]) == 5
    for entry in state["ax"]:
        if entry["role"] == "menuitem":
            disabled = [bool(n["disabled"]) for n in controls if n["role"] == "MenuItem" and n["label"] == entry["name"]]
            check(entry["name"] + " disabled", disabled, [bool(entry["attrs"].get("disabled"))])


if __name__ == "__main__":
    verify("menu-context", "MenuScopes", 15, {"Button": "button", "MenuItem": "menuitem"}, inspect)
