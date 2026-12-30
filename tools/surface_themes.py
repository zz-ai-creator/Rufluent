"""Check public foreground, surface, separator and backdrop tokens on real components."""
import json
from PIL import Image
from visual_matrix import VisualMatrix, digest


MODES = ("custom", "standard", "restore")
SCENES = ("base", "hint", "inverse", "dialog", "drawer")


def plan(matrix, key, theme, scale):
    actions = []

    def click(x):
        actions.extend([{"pointerMove": [x, 40]}, {"pointerDown": [x, 40]},
                        {"pointerUp": [x, 40]}, {"pointerMove": [1, 1]}])

    for mode in MODES:
        if mode != "custom":
            click(64)
        for scene in SCENES:
            if scene in ("hint", "inverse"):
                actions.append({"pointerMove": [496 if scene == "hint" else 640, 40]})
            if scene in ("dialog", "drawer"):
                click(208 if scene == "dialog" else 352)
            path = matrix.root / f"{key}-{mode}-{scene}.png"
            actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": path.as_posix()}])
            if scene in ("dialog", "drawer"):
                click(864)
                actions.append({"advanceMs": 600})
            if scene in ("hint", "inverse"):
                actions.extend([{"pointerMove": [1, 1]}, {"advanceMs": 600}])
    matrix.add(key, theme, scale, actions, motion="reduce")


def run(matrix):
    for theme in ("light", "dark"):
        for scale in (1, 2):
            plan(matrix, f"{theme}-{scale}", theme, scale)
    return matrix.run(source="examples/themes/src/Surfaces.rv")


# Boxes on the native sample page, in CSS pixels. This is a token test, not
# a substitute for the per-component geometry and expanded pixel comparisons.
BASE = {
    "Card": (24, 136, 248, 56), "Alternative": (24, 220, 248, 56),
    "Disabled": (24, 304, 248, 56), "Outline": (24, 388, 248, 56),
    "Default": (304, 136, 248, 66), "Inverted": (304, 230, 248, 66),
    "Brand": (304, 324, 248, 66), "Inline": (584, 136, 320, 32),
    "Menu": (584, 196, 300, 42), "Avatar": (584, 266, 56, 56),
}


def rgb(value):
    assert value.startswith("rgb(")
    r, g, b = map(int, value[4:-1].split(","))
    return r, g, b


def boxes(scene, nodes):
    def bounds(n):
        b = n["bounds"]
        return tuple(b[k] for k in ("x", "y", "width", "height"))

    if scene == "base":
        for name, box in BASE.items():
            assert any(bounds(n) == box for n in nodes), name
        return BASE
    role, label = {"dialog": ("Dialog", "Surface"), "drawer": ("Dialog", "Panel")}.get(
        scene, ("Tooltip", "MMMMM"))
    panel, = [n for n in nodes if n["role"] == role and n["label"] == label]
    return {scene: bounds(panel)}


def inspect(matrix, key, result):
    theme, scale = key.split("-")
    scale = int(scale)
    source = matrix.args.reference / (theme + ".json")
    web = json.loads(source.read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    states = web["states"]
    assert states["custom"] == states["restore"] != states["standard"]
    rows = matrix.report["cases"][key] = {"source": digest(source), "checks": []}
    frames = [step["elements"] for step in result["steps"] if "elements" in step]
    assert len(frames) == len(MODES) * len(SCENES)
    normal = {}

    def check(mode, name, prop, expected, actual):
        entry = [mode, name, prop, expected, actual]
        rows["checks"].append(entry)
        if actual != expected:
            matrix.report["issues"].append([key, *entry])

    for mode in MODES:
        palette = states[mode]
        for scene in SCENES:
            nodes = frames.pop(0)
            geometry = [(n["label"], n["role"], n["layoutBounds"], n["bounds"]) for n in nodes]
            path = matrix.root / f"{key}-{mode}-{scene}.png"
            if mode == "custom":
                normal[scene] = geometry, digest(path)
            else:
                check(mode, scene, "same boxes", True, normal[scene][0] == geometry)
                if mode == "restore":
                    check(mode, scene, "restored", normal[scene][1], digest(path))
            with Image.open(path) as image:
                assert image.size == (928 * scale, 510 * scale)
                image = image.convert("RGB")

            def point(x, y):
                return image.getpixel((round(x * scale), round(y * scale)))

            for name, (x, y, w, h) in boxes(scene, nodes).items():
                css = palette[name]
                crop = image.crop(tuple(round(v * scale) for v in (x+3, y+3, x+w-3, y+h-3)))
                ink = rgb(css["fg"])
                check(mode, name, "ink", True, ink in {color for _, color in crop.getcolors(crop.width*crop.height)})
                if name != "Outline":
                    sample = point(x+w/2, y+6) if name == "Avatar" else point(x+w-8, y+h/2)
                    check(mode, name, "fill", rgb(css["bg"]), sample)
                if name in ("Outline", "Disabled", "Inline", "Avatar"):
                    edge = point(x+w/2, y) if name == "Avatar" else point(x+w-1, y+h/2)
                    check(mode, name, "stroke", rgb(css["rim" if name in ("Outline", "Disabled") else "edge"]), edge)
            if scene in ("drawer", "dialog"):
                color = palette[scene + "Shade"]["bg"]
                if mode == "standard":
                    assert color == ("rgba(0, 0, 0, 0.4)" if theme == "light" else "rgba(0, 0, 0, 0.5)")
                else:
                    check(mode, scene, "backdrop", rgb(color), point(876, 473))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="surface-themes")
    for key, result in run(m).items():
        inspect(m, key, result)
    (m.out / "report.json").write_text(json.dumps(m.report, indent=2), encoding="utf-8")
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
