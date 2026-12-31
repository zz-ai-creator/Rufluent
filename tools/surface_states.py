"""Check selected card and interactive tree surfaces against the React theme."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ("custom", "Archive-hover", "Archive-pressed", "Filled-hover", "Alternative-hover",
         "Outline-hover", "Subtle-hover", "Clear-hover", "Clear-pressed", "standard", "restore")


def frames(matrix, key):
    source = matrix.args.reference / (key + ".json")
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    for mode, state in zip(MODES, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len({r["name"] for r in state["rows"]}) == 6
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
    return matrix.run(source="examples/themes/src/SurfaceStates.rv")


def parts(nodes):
    found = {}
    for node in nodes:
        if node["type"] == "div" and node["label"] in ("Filled", "Alternative", "Outline", "Subtle", "Clear"):
            name = node["label"]
            if node["role"] == "Group":
                assert name not in found
                found[name] = node
    item, = (n for n in nodes if n["role"] == "TreeItem" and n["label"] == "Archive")
    found["Archive"] = nodes[nodes.index(item) + 1]
    assert found["Archive"]["type"] == "div"
    return found


def probes(row):
    x, y, w, h = row["box"]
    points = [(x + w / 2, y + 8)]
    if row["name"] != "Archive":
        points.append((x + 0.5, y + h / 2))
    return points


def restored(samples, root):
    # A drag can leave selected text through a theme change. Match the whole
    # final image to every equivalent captured state, including a clean start
    # when the reference sequence explicitly clears the selection.
    last, rows = samples[-1]
    assert rows == samples[0][1], "reference theme did not restore"
    expected, actual = digest(last), digest(root / last.name)
    matches = [digest(png) == expected for png, _ in samples[:-1]]
    assert any(matches), "no exact reference frame for restored state"
    return matches == [digest(root / png.name) == actual for png, _ in samples[:-1]]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = [(png, state["rows"]) for png, state in frames(matrix, key)]
    score(matrix, result, key, int(key[-1]), source, actions, samples, size=(384, 440),
          find_parts=parts, probes=probes)
    if not restored(samples, matrix.root):
        matrix.report["issues"].append([key, "theme", "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="surface-states")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
