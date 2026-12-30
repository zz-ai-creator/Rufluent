"""Compare navigation surface tokens at settled pointer states."""
import json
from theme_regions import score
from visual_matrix import VisualMatrix, digest


MODES = ("custom", "standard", "restore")
STATES = ("rest", "app", "static", "selected", "primary", "press", "secondary", "pin", "drawer")


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for mode in MODES:
                if mode != "custom":
                    actions.extend([{"pointerMove": [64, 32]}, {"pointerDown": [64, 32]}, {"pointerUp": [64, 32]}])
                for state, point in zip(STATES, ([1, 1], [100, 98], [100, 136], [100, 176], [100, 216],
                                                  [100, 216], [258, 216], [258, 216], [448, 140]), strict=True):
                    press = state in ("press", "pin")
                    actions.append({"pointerDown" if press else "pointerMove": point})
                    path = matrix.root / f"{key}-{mode}-{state}.png"
                    actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": path.as_posix()}])
                    if press:
                        actions.append({"pointerUp": point})
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/themes/src/NavTokens.rv")


def parts(nodes):
    def one(label, tag):
        n, = [v for v in nodes if v["label"] == label and v["type"] == tag]
        return n

    def container(*children):
        def contains(node):
            box = node["layoutBounds"]
            for child in children:
                rect = child["layoutBounds"]
                if any(box[k] > rect[k] or box[k]+box[s] < rect[k]+rect[s]
                       for k, s in (("x", "width"), ("y", "height"))):
                    return False
            return True
        return min((n for n in nodes if n["type"] == "div" and contains(n)),
                   key=lambda v: v["layoutBounds"]["height"] * v["layoutBounds"]["width"])

    data = {k: one(k, "button") for k in ("Calendar", "Home", "Profile", "Settings", "Budget")}
    data["More"] = one("More", "div")
    data["Workspace"] = container(one("Workspace", "span"))
    data["Pin"] = one("Pin budget", "button")
    data["Split"] = container(data["Budget"], data["Pin"])
    b = data["Home"]["layoutBounds"]
    data["HomeIndicator"], = [n for n in nodes if n["type"] == "span" and n["layoutBounds"]["x"] < b["x"]
                              and b["y"] <= n["layoutBounds"]["y"] < b["y"] + b["height"]]
    return data


def probes(row):
    x, y, w, h = row["box"]
    if row["name"].endswith("Indicator"):
        return [(x+w/2, y+h/2)]
    if row["name"] == "More":
        return [(x+w/2, y+h-16)]
    if row["name"] == "Pin":
        return [(x+w/2, y+h-5)]
    if row["name"] == "Split":
        return [(x+w/2, y+h/2), (x+w-12, y+h-5)]
    return [(x+w-16, y+h/2)]


def indicator(item):
    # Fluent medium navigation has 10px leading padding and a 16px indicator offset.
    x, y, _, h = item["box"]
    return dict(name=item["name"]+"Indicator", box=[x+10-16, y+(h-20)/2, 4, 20])


def clipped_indicator(rows):
    # A drawer clips the entire pseudo-element. Score its footprint even
    # though neither the pseudo-element nor a visible native box is exposed.
    region = indicator(next(row for row in rows if row["name"] == "Profile"))
    return [dict(region, probes=probes(region))]


def inspect(matrix, key, result):
    scale = int(key[-1])
    source = matrix.args.reference / (key + ".json")
    meta = json.loads(source.read_bytes())
    assert meta["version"] == "9.75.0" and meta["browser"].startswith("159.")
    states = meta["states"]
    assert list(states) == [f"{mode}-{state}" for mode in MODES for state in STATES]
    frames = {}
    for name, data in states.items():
        png = matrix.args.reference / f"{key}-{name}.png"
        assert data["hashes"] == [digest(png)] * 5
        assert len(data["row"]) == 9
        rows = [dict(v, name=k) for k, v in data["row"].items()]
        # The selected stripe extends outside the row's focus margin.
        rows.append(indicator(next(row for row in rows if row["name"] == "Home")))
        frames[name] = png, rows
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    score(matrix, result, key, scale, source, actions, frames, size=(640, 320),
          find_parts=parts, probes=probes, extra_regions=clipped_indicator)
    for name, (png, _) in frames.items():
        if name.startswith("restore-"):
            original = matrix.root / png.name.replace("-restore-", "-custom-")
            if digest(matrix.root / png.name) != digest(original):
                matrix.report["issues"].append([png.stem, "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="nav-tokens")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
