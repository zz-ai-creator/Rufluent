"""Check tab padding, icon gaps, indicator insets and circular list gaps together."""
from spacing_matrix import verify


NAMES = [f"{size}-{mode}-{text}" for size in ("small", "medium", "large")
         for mode in ("row", "column", "round", "stack") for text in ("Home", "Files")]


def parts(nodes):
    tabs = [n for n in nodes if n["role"] == "Tab"]
    found = {n["label"]: n for n in tabs}
    assert len(tabs) == len(NAMES) and set(found) == set(NAMES)
    return found


if __name__ == "__main__":
    verify("tabs", "tab-spacing", "examples/tabs/src/TabSpacing.rv", (924, 536), NAMES, parts)
