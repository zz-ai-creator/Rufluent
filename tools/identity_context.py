"""Verify ID prefixes, explicit overrides and restoration after nested providers."""
from context_matrix import verify


class Identity:
    def __init__(self):
        self.suffixes = {}

    def __call__(self, index, state, nodes, controls, check):
        if index == 0:
            self.suffixes.clear()
        assert state["count"] == len(state["boxes"]) == 7
        for box in state["boxes"]:
            label = box["label"]
            if "htmlFor" not in box:
                continue
            assert box["htmlFor"] == box["id"]
            prefix = box["labelId"].split("field-")[0]
            inputs = [n for n in controls if n["role"] == "TextInput" and n["label"] == label]
            check(label + " input", len(inputs), 1)
            for node in inputs:
                ref = node["labelledBy"]
                check(label + " prefix", (ref or "").startswith(prefix + "field-"), True)
                check(label + " relation", sum(n["elementId"] == ref for n in nodes), 1)
                element = node["elementId"] or ""
                if label == "Fixed":
                    check("provided", element, "explicit")
                else:
                    check(label + " id", element.startswith(prefix + "field-"), True)
                    suffix = element[len(prefix):]
                    check(label + " stable", suffix, self.suffixes.setdefault(label, suffix))


if __name__ == "__main__":
    verify("identity-context", "Identity", 8, {"Button": "button", "TextInput": "textbox"},
           Identity(), height=420, siblings=("Phase.rv",))
