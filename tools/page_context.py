"""Verify tab selection and click delegation under a carousel provider."""
from context_matrix import verify


def inspect(index, state, nodes, controls, check):
    assert state["count"] == 2 and len(state["boxes"]) == 5
    check("selected", sorted(n["label"] for n in controls if n["role"] == "Tab" and n["selected"]),
          sorted(n["name"] for n in state["ax"] if n["attrs"].get("selected")))


if __name__ == "__main__":
    verify("page-context", "Pages", 10, {"Button": "button", "Tab": "tab", "TabList": "tablist"}, inspect)
