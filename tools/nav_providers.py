"""Verify navigation density, current item and expansion in settled states."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    status = [n["label"] for n in nodes if n["label"] in ("Files expanded", "Files collapsed")]
    check("status", status, [state["status"]])
    targets = {}
    for i, box in enumerate(state["boxes"]):
        label = box["label"]
        targets[i] = dict(control_name=label)
        for node in controls:
            if node["label"] == label:
                check(label + " current", node["current"], box["current"])
                expanded = None if box["expanded"] is None else box["expanded"] == "true"
                check(label + " expanded", node["expanded"], expanded)
    return targets


if __name__ == "__main__":
    verify("nav-providers", "Navigation", 20, {"Button": "button", "Image": "image"},
           inspect, advance_ms=600, panel_text=True, siblings=("CategoryStatus.rv",))
