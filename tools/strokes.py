"""Compare shared border tokens and RTL tag separators against Fluent React."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest

MODES = ("custom", "standard", "restore")
THUMBS = ("ColorArea__thumb", "AlphaSlider__thumb", "ColorSlider__thumb")


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for mode in MODES:
                if mode != "custom":
                    actions.extend([{"pointerMove": [64, 32]}, {"pointerDown": [64, 32]}, {"pointerUp": [64, 32]}])
                path = matrix.root / f"{key}-{mode}.png"
                actions.extend([{"pointerMove": [1, 1]}, {"advanceMs": 600}, {"tree": True},
                                {"screenshot": path.as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/themes/src/Strokes.rv")


def parts(nodes):
    def one(tag, label):
        match, = (n for n in nodes if n["type"] == tag and n["label"] == label)
        return match

    def enclosing(tag, child):
        b = child["layoutBounds"]
        def covers(n):
            a = n["layoutBounds"]
            return all(a[k] <= b[k] and a[k]+a[s] >= b[k]+b[s]
                       for k, s in (("x", "width"), ("y", "height")))
        return max((n for n in nodes if n["type"] == tag and covers(n)),
                   key=lambda n: n["layoutBounds"]["width"])

    data = {"Tile": one("img", "Tile")}
    for label in ("Paper", "Locked"):
        data[label] = enclosing("span", one("span", label))
    for label in ("Open", "Print", "Plan", "Read", "Save"):
        data[label] = one("button", label)
        title = "Remove " + label.lower()
        data[title] = one("button", label+" "+title)
    # Both the rail and thumb are anonymous divs. Match them by the range
    # controls they accompany, in this fixture's static paint order.
    divs = [n for n in nodes if n["type"] == "div"]
    def preceding(label):
        return sum(n["type"] == "div" for n in nodes[:nodes.index(one("input", label))])
    end = preceding("Saturation")
    area, _, _, thumb, _ = divs[end-5:end]
    data["ColorArea"] = area
    data[THUMBS[0]] = thumb
    for slot, label in (("AlphaSlider", "Opacity"), ("ColorSlider", "Hue")):
        start = preceding(label)
        data[slot+"__rail"], data[slot+"__thumb"] = divs[start:start+2]
    return data


def probes(row):
    name = row["name"]
    x, y, w, h = row["box"]
    if name.startswith("Remove "):
        return [(x+w-0.5 if name == "Remove save" else x+0.5, y+h/2)]
    if name in THUMBS or name in ("Open", "Plan", "Save", "ColorSlider__rail"):
        return []
    return [(x+w/2, y+0.5), (x+w/2, y+h-0.5)]


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    meta = json.loads(source.read_bytes())
    assert meta["version"] == "9.75.0" and meta["browser"].startswith("159.")
    frames = []
    for mode, state in zip(MODES, meta["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert len(state["rows"]) == len(set(row["name"] for row in state["rows"])) == 19
        frames.append((png, state["rows"]))
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    score(matrix, result, key, int(key[-1]), source, actions, frames, size=(688, 480),
          find_parts=parts, probes=probes, transformed=THUMBS)
    if digest(matrix.root / frames[0][0].name) != digest(matrix.root / frames[-1][0].name):
        matrix.report["issues"].append([key, "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="strokes")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
