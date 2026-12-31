"""Verify rating provider geometry, radio order and controlled values."""
from context_matrix import check_form_controls, verify
from visual_matrix import static_template_order


ROLES = {"Button": "button", "Radio": "radio", "TextInput": "textbox"}


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [3, 3]
    assert [box["label"] for box in state["boxes"]] == ["Change mode", "", "", "", "", "", "", "After"]
    # In this static example each radio has a distinct source position. Focus can
    # change paint order, so compare relative source order, never template IDs.
    radios = static_template_order(n for n in controls if n["role"] == "Radio")
    check("radio order", [n["label"] for n in radios], [n["name"] for n in state["ax"] if n["role"] == "radio"])
    check_form_controls(state, controls, ROLES, check)
    targets = {0: dict(control_name="Change mode"), 7: dict(control_name="After")}
    for start, row in ((1, "display"), (4, "edit")):
        for i in range(3):
            name = f"{row}-{i + 1}"
            targets[start + i] = dict(label=name, element_id=name)
    return targets


if __name__ == "__main__":
    verify("rating-context", "Stars", 11, ROLES, inspect, advance_ms=64, panel_text=True)
