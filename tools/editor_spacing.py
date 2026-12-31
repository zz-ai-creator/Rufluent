"""Compare the shared horizontal and vertical editor spacing tokens."""
import sys

from spacing_matrix import verify


NAMES = [f"{size}-{key}" for size in ("small", "medium", "large")
         for key in ("Input", "SearchBox", "Textarea", "Select")]


def parts(nodes):
    groups = [n for n in nodes if n["role"] == "Group" and n["label"] in NAMES]
    found = {n["label"]: n for n in groups}
    assert len(groups) == len(NAMES) and set(found) == set(NAMES)
    return found


def search_input(nodes, size):
    group = parts(nodes)[size + "-SearchBox"]["layoutBounds"]
    targets = [n for n in nodes if n["type"] == "input" and n["label"] == "SearchBox"
               and group["x"] <= n["layoutBounds"]["x"] < group["x"] + group["width"]
               and group["y"] <= n["layoutBounds"]["y"] < group["y"] + group["height"]]
    assert len(targets) == 1
    return targets[0]


if __name__ == "__main__":
    focus = "--focus" in sys.argv
    if focus:
        sys.argv.remove("--focus")
    targets = {size + "-" + mode: lambda nodes, s=size: search_input(nodes, s)
               for mode in ("custom", "custom-rtl") for size in ("small", "medium", "large")}
    verify("themes", "editor-focus" if focus else "editor-spacing", "examples/themes/src/EditorSpacing.rv",
           (840, 340), NAMES, parts, focus_targets=targets if focus else None)
