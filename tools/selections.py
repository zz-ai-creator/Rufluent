"""Check selected tab, indicator and tag colors against the React theme."""
import json

from theme_regions import score
from helper_controls import shot_trees
from visual_matrix import VisualMatrix, digest


TARGETS = ("Files", "Tuesday", "Red", "Spring", "Summer", "Browse", "Keep", "Remove")
FOCUS = ("Browse-focus", "Keep-focus", "Remove-focus")
MODES = ("custom", *(name + "-" + event for name in TARGETS for event in ("hover", "pressed")),
         "standard", "restore")


def frames(matrix, key):
    source = matrix.args.reference / (key + ".json")
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    modes = FOCUS if data["states"][0]["mode"] == FOCUS[0] else MODES
    for mode, state in zip(modes, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len({r["name"] for r in state["rows"]}) == 17
        yield png, state


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for png, state in frames(matrix, key):
                actions.extend(state["actions"])
                actions.extend([{"advanceMs": 600}, {"tree": True},
                                {"screenshot": (matrix.root / png.name).as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/themes/src/Selections.rv")


def parts(nodes):
    found = {}
    for n in nodes:
        if n["role"] == "Tab" or (n["type"] == "button" and n["label"] in ("Keep", "Browse", "Keep Remove")):
            name = "Remove" if n["label"] == "Keep Remove" else n["label"]
            assert name not in found
            found[name] = n
    for name in ("Index", "Topic"):
        label, = (n for n in nodes if n["type"] == "span" and n["label"] == name)
        box = label["layoutBounds"]

        def contains(parent):
            return all(parent[k] <= box[k] and parent[k]+parent[s] >= box[k]+box[s]
                       for k, s in (("x", "width"), ("y", "height")))

        found[name] = max((n for n in nodes if n["type"] == "span" and contains(n["layoutBounds"])),
                          key=lambda n: n["layoutBounds"]["width"])
    return found


def probes(row):
    x, y, w, h = row["box"]
    if row["name"] in ("Files", "Monday"):
        return [(x+w/2, y+h-2), (x+20, y+h/2)]
    if row["name"] == "Remove":
        return [(x+0.5, y+h/2), (x+4, y+h/2)]
    return [(x+w/2, y+4)]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = [(png, state["rows"]) for png, state in frames(matrix, key)]
    score(matrix, result, key, int(key[-1]), source, actions, samples, size=(480, 392),
          find_parts=parts, probes=probes)
    if len(samples) == len(FOCUS):
        trees = shot_trees(actions, result["steps"])
        for (png, rows), mode in zip(samples, FOCUS, strict=True):
            wanted = [row["name"] for row in rows if row["focused"]]
            assert wanted == [mode.removesuffix("-focus")]
            actual = [name for name, node in parts(trees[png.name]).items() if node["focused"]]
            if actual != wanted:
                matrix.report["issues"].append([png.stem, "tag", "focus", actual, wanted])
    elif digest(matrix.root / samples[0][0].name) != digest(matrix.root / samples[-1][0].name):
        matrix.report["issues"].append([key, "theme", "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="selections")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
