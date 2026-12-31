"""Compare single and multiple selection in nested listbox and combobox contexts."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == 3 and len(state["boxes"]) == 5
    for entry in state["ax"]:
        if entry["role"] == "button":
            continue
        field = "checked" if entry["role"] == "menuitemcheckbox" else "selected"
        expected = entry["attrs"][field] in (True, "true")
        for node in controls:
            if node["label"] == entry["name"]:
                check(field, node[field], expected)
                check("disabled", bool(node["disabled"]), bool(entry["attrs"].get("disabled")))


if __name__ == "__main__":
    verify("box-context", "BoxScopes", 19,
           {"Button": "button", "Option": "option", "MenuItemCheckbox": "menuitemcheckbox"}, inspect,
           siblings=("LegacyStatus.rv",))
