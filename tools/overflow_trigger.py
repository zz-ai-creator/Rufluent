"""Check the overflow trigger under the standard and a custom theme."""
import json

from helper_controls import shot_trees
from theme_regions import score
from visual_matrix import VisualMatrix, digest


KEYBOARD = ("keyboard-focus", "keyboard-open", "keyboard-return")
MODES = tuple(palette + "-" + mode for palette in ("standard", "custom")
              for mode in ("rest", "hover", "press", "open", "close"))


def frames(matrix, key):
    source = matrix.args.reference / (key + ".json")
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    modes = KEYBOARD if data["states"][0]["mode"] == KEYBOARD[0] else MODES
    for mode, state in zip(modes, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len({r["name"] for r in state["rows"]}) == 1
        row, = state["rows"]
        stage = mode.split("-")[-1]
        assert row["expanded"] == (stage == "open")
        assert row["pressed"] == (stage == "press")
        assert row["hover"] == (stage in ("hover", "press"))
        yield png, state


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for png, state in frames(matrix, key):
                actions.extend(state["actions"])
                actions.extend([{"advanceMs": 112}, {"tree": True},
                                {"screenshot": (matrix.root / png.name).as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/themes/src/OverflowTrigger.rv")


def parts(nodes):
    button, = (n for n in nodes if n["type"] == "button" and n["label"] != "Theme")
    return {"More": button}


def probes(row):
    x, y, w, h = row["box"]
    return [(x+w/2, y+1), (x+w/2, y+8)]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = [(png, state["rows"]) for png, state in frames(matrix, key)]
    score(matrix, result, key, int(key[-1]), source, actions, samples, size=(400, 320),
          find_parts=parts, probes=probes)
    trees = shot_trees(actions, result["steps"])
    for web, (row,) in samples:
        actual = parts(trees[web.name])["More"]["expanded"]
        if actual != row["expanded"]:
            matrix.report["issues"].append([web.stem, "More", "expandedState", actual, row["expanded"]])
        if "-keyboard-" in web.stem:
            assert row["focused"] != row["surfaceFocus"] == row["expanded"]
            focused = parts(trees[web.name])["More"]["focused"]
            surface = any(n["focused"] and n["role"] == "Dialog" for n in trees[web.name])
            if (focused, surface) != (row["focused"], row["surfaceFocus"]):
                matrix.report["issues"].append([web.stem, "More", "focus", focused, surface])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="overflow-trigger")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
