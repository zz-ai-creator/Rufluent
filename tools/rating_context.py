"""Verify rating provider geometry, radio order and controlled values."""
from context_matrix import verify


ROLES = {"Button": "button", "Radio": "radio", "TextInput": "textbox"}


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [3, 3]
    assert [box["label"] for box in state["boxes"]] == ["Change mode", "", "", "", "", "", "", "After"]
    # In this static example each radio has a distinct source position. Focus can
    # change paint order, so compare relative source order, never template IDs.
    radios = sorted((n for n in controls if n["role"] == "Radio"), key=lambda n: n["template"])
    check("radio order", [n["label"] for n in radios], [n["name"] for n in state["ax"] if n["role"] == "radio"])
    for n in controls:
        label = n["label"]
        matches = [a for a in state["ax"] if a["role"] == ROLES[n["role"]] and a["name"] == label]
        check(label + " AX count", len(matches), 1)
        if len(matches) != 1:
            continue
        ax, = matches
        attrs = ax["attrs"]
        check(label + " disabled", n["disabled"], attrs.get("disabled", False))
        if n["role"] == "TextInput":
            for prop in ("value", "description"):
                check(prop, n[prop], ax.get(prop))
            check("required", n["required"], attrs["required"])
            check("invalid", n["invalid"], attrs["invalid"] == "true")
        if n["role"] == "Radio":
            check(label + " checked", n["checked"], attrs["checked"] == "true")
    targets = {0: dict(control_name="Change mode"), 7: dict(control_name="After")}
    for start, row in ((1, "display"), (4, "edit")):
        for i in range(3):
            name = f"{row}-{i + 1}"
            targets[start + i] = dict(label=name, element_id=name)
    return targets


if __name__ == "__main__":
    verify("rating-context", "Stars", 11, ROLES, inspect, advance_ms=64, panel_text=True)
