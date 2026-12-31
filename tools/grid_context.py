"""Compare table and grid contexts including cell coordinates and disabled states."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == 3 and len(state["boxes"]) == 5
    for entry in state["ax"]:
        if entry["role"] == "button":
            continue
        for node in controls:
            if node["label"] == entry["name"]:
                check("disabled", bool(node["disabled"]), bool(entry["attrs"].get("disabled")))
    for j, box in enumerate(state["boxes"]):
        label = box["label"]
        for node in controls:
            if node["role"] == "GridCell" and label in (node["label"], node["elementId"]):
                check(label + " coordinates", [node["rowIndex"], node["columnIndex"]], [0, j - 1])


if __name__ == "__main__":
    verify("grid-context", "GridScopes", 12, {"Button": "button", "GridCell": "gridcell"}, inspect)
