"""Check stacked avatar and slider rings against the React theme."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ("custom", "standard", "restore")


def frames(matrix, key):
    source = matrix.args.reference / (key + ".json")
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    for mode, state in zip(MODES, data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len({r["name"] for r in state["rows"]}) == 7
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
    return matrix.run(source="examples/themes/src/Rings.rv")


def parts(nodes):
    found = {}
    avatars = [n for n in nodes if n["role"] == "Image"]
    buttons = [n for n in nodes if n["type"] == "button" and n["label"] != "Theme"]
    assert len(avatars) == 4 and len(buttons) == 2
    for i, group in enumerate(("Readers", "Writers")):
        for item in avatars[2*i:2*i+2]:
            found[group+" "+item["label"]] = item
        found[group+" More"] = buttons[i]
    hue, = (n for n in nodes if n["type"] == "input" and n["label"] == "Hue")
    rail, thumb = [n for n in nodes[nodes.index(hue)+1:] if n["type"] == "div"][:2]
    assert rail["layoutBounds"]["width"] > thumb["layoutBounds"]["width"]
    found["Hue"] = thumb
    return found


def probes(row):
    x, y, w, h = row["box"]
    return [(x+w/2, y+2)] if row["name"] == "Hue" else []


def margin_probes(row):
    x, y, w, h = row["box"]
    return [] if row["name"] == "Hue" else [(x+w/2, y-1)]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = [(png, state["rows"]) for png, state in frames(matrix, key)]
    score(matrix, result, key, int(key[-1]), source, actions, samples, size=(384, 272),
          find_parts=parts, probes=probes, transformed=("Hue",), margin_probes=margin_probes)
    if digest(matrix.root / samples[0][0].name) != digest(matrix.root / samples[-1][0].name):
        matrix.report["issues"].append([key, "theme", "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="theme-rings")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
