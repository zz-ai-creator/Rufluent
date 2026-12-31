"""Verify logical event routing as a portal moves, hides and remounts."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    targets = {}
    for i, box in enumerate(state["boxes"]):
        label = box["label"]
        if label in ("source", "outlet", "alt", "history"):
            targets[i] = dict(element_id=label)
        else:
            targets[i] = dict(control_name=label)
        if label == "history":
            check("history", [n["text"] for n in nodes if n["elementId"] == label], [state["history"]])
        if label == "Open report":
            parent = [n["layoutBounds"]["y"] for n in nodes if n["elementId"] == state["target"]]
            check("mount count", len(parent), 1)
            check("destination", [n["layoutBounds"]["y"] for n in controls if n["label"] == label], parent)
    return targets


if __name__ == "__main__":
    verify("portal", "Portal", 29, {"Button": "button"}, inspect, advance_ms=64, panel_text=True, height=420)
