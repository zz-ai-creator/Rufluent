"""Check shared button, icon, breadcrumb and required label spacing."""
import sys

from spacing_matrix import verify


KEYS = ["Create", "Pinned", "Options", "View", "Share", "More", "Home", "Project"]
NAMES = [f"{i}-{key}" for i in range(3) for key in KEYS]


def parts(nodes):
    found = {}
    for key in KEYS:
        if key == "Project":
            group = [n for n in nodes if n["type"] == "label"]
        else:
            group = [n for n in nodes if n["type"] == "button" and n["label"] == key]
        assert len(group) == 3, (key, len(group))
        for i, node in enumerate(sorted(group, key=lambda n: n["template"])):
            found[f"{i}-{key}"] = node
    return found


if __name__ == "__main__":
    focus = "--focus" in sys.argv
    if focus:
        sys.argv.remove("--focus")
    verify("themes", "button-focus" if focus else "button-spacing", "examples/themes/src/ButtonSpacing.rv",
           (744, 572), NAMES, parts, keyboard=KEYS[:-1] if focus else ())
