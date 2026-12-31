"""Check brand teaching surface, actions and indicators against the React theme."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ("base", "baseHover", "basePress", "custom", "customHover", "customPress")


def frames(matrix, key):
    source = matrix.args.reference / (key + ".json")
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    for mode, state in zip(MODES, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len({r["name"] for r in state["rows"]}) == 7
        primary = state["rows"][5]
        assert primary["name"] == "Try it"
        assert primary["pressed"] == mode.endswith("Press")
        assert primary["hover"] == mode.endswith(("Hover", "Press"))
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
    return matrix.run(source="examples/themes/src/TeachingColors.rv")


def parts(nodes):
    result = {}
    for name in ("Tips", "Dismiss", "Steps", "A", "B", "Try it", "Later"):
        found, = (n for n in nodes if n["label"] == name and n["type"] in ("button", "div"))
        result[name] = found
    return result


def probes(row):
    x, y, w, h = row["box"]
    if row["name"] == "Tips":
        return [(x+12, y+h/2)]
    if row["name"] == "Dismiss":
        return [(x+2, y+2)]
    if row["name"] in ("Try it", "Later"):
        return [(x+5, y+h/2), (x+10, y+6)]
    return [(x+w/2, y+h/2)]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = [(png, state["rows"]) for png, state in frames(matrix, key)]
    score(matrix, result, key, int(key[-1]), source, actions, samples, size=(456, 344),
          find_parts=parts, probes=probes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="teaching-colors")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
