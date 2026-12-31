"""Compare accordion scopes and stable panel content against recorded Fluent states."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == ([3] if index < 12 else [4]) and len(state["boxes"]) == 6
    for n in controls:
        label = n["label"]
        attrs = next(a["attrs"] for a in state["ax"] if a["name"] == label)
        check(label + " disabled", n["disabled"], attrs.get("disabled", False))
        check(label + " expanded", n["expanded"], attrs.get("expanded"))
    check("history", [n["text"] for n in nodes if n["elementId"] == "history"], [state["history"]])


if __name__ == "__main__":
    verify("accordion-contexts", "Sections", 16, {"Button": "button", "Radio": "radio", "TextInput": "textbox"},
           inspect, panel_text=True)
