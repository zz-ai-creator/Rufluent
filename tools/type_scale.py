"""Check all text presets, their computed styles and theme restoration in one host."""
import json
from pathlib import Path

from PIL import Image, ImageChops

from theme_regions import score
from type_matrix import flat_errors, peak_channel
from visual_matrix import VisualMatrix, digest


NAMES = [row["inspect"] for row in json.loads(Path("examples/typography/test.json").read_bytes())]
assert len(NAMES) == len(set(NAMES)) == 18


def frames(matrix, key):
    path = matrix.args.reference / (key + ".json")
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    for mode, state in zip(("standard", "custom", "restore"), data["states"], strict=True):
        png = matrix.args.reference / f"{key}-{mode}.png"
        assert state["mode"] == mode and state["hashes"] == [digest(png)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        assert all((r["fontFamily"] == "Arial") == (mode == "custom") for r in state["rows"])
        yield png, state


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = []
            for png, state in frames(matrix, key):
                actions.extend(state["actions"])
                actions.append({"advanceMs": 600})
                actions.extend({"inspect": name} for name in NAMES)
                actions.extend([{"tree": True}, {"screenshot": (matrix.root / png.name).as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
    return matrix.run(source="examples/typography/src/Providers.rv")


def parts(nodes):
    labels = [node for node in nodes if node["label"] in NAMES]
    assert sorted(n["label"] for n in labels) == sorted(NAMES)
    return {n["label"]: n for n in labels}


def inspect(matrix, key, result):
    source = matrix.args.reference / (key + ".json")
    actions = json.loads((matrix.root / (key + ".json")).read_bytes())
    samples = list(frames(matrix, key))
    scale = int(key[-1])
    score(matrix, result, key, scale, source, actions,
          [(web, s["rows"]) for web, s in samples], size=(480, 680),
          find_parts=parts, probes=lambda _: [])
    issues = matrix.report["issues"]
    steps = iter(s for a, s in zip(actions, result["steps"], strict=True) if "inspect" in a)
    for web, state in samples:
        metrics = matrix.report["cases"][key][web.name]
        metrics["styles"] = {}
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            ref = a.convert("RGB")
            flat = flat_errors(ref, peak_channel(ImageChops.difference(ref, b.convert("RGB"))))
        for row in state["rows"]:
            name = row["name"]
            step = next(steps)
            assert step["label"] == name
            styles = metrics["styles"][name] = {}
            for prop in ("fontSize", "fontWeight", "lineHeight"):
                actual = styles[prop] = step["style"][prop]
                if actual != row[prop]:
                    issues.append([web.stem, name, prop, actual, row[prop]])
            x, y, w, h = row["box"]
            crop = flat.crop(tuple(round(n * scale) for n in (x, y, x+w, y+h)))
            peak = styles["flatPeak"] = crop.getextrema()[1]
            if peak > 1:
                issues.append([web.stem, name, "flat", peak])
    assert next(steps, None) is None
    if digest(matrix.root / samples[0][0].name) != digest(matrix.root / samples[-1][0].name):
        issues.append([key, "theme", "restore"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("typography", prefix="type-scale")
    for key, result in run(m).items():
        inspect(m, key, result)
    m.finish()
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
