"""Compare TagPicker sizes and appearances across four native profiles."""
from context_regions import context_bounds
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest

PHASES = {
    "input": [],
    "tags": [{"click": "Toggle tags"}],
    "hidden": [{"click": "Switch editor"}],
    "button": [{"click": "Toggle tags"}],
    "hover": [{"pointerMove": [80, 90]}],
    "filled": [{"pointerMove": [680, 260]}],
    "focus": [{"focus": "large underline"}],
    "lighter": [{"focus": "extra-large filled-lighter"}],
    "restore": [{"pointerMove": [1, 1]}, {"click": "Switch editor"}],
}


def prepare(matrix, key):
    theme, scale = key.split("-")
    scale = int(scale)
    source = matrix.args.reference / (key + ".json")
    ref = json.loads(source.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert list(ref["phases"]) == list(PHASES)
    actions = []
    indices = {}
    for phase, commands in PHASES.items():
        rows = ref["phases"][phase]["rows"]
        assert len(rows) == 12
        actions.extend(commands)
        indices[phase] = len(actions)
        actions.append({"tree": True})
        if phase in ("input", "button"):
            prefix = "Pick " if phase == "button" else ""
            actions.extend({"inspect": prefix + row["name"]} for row in rows)
        actions.append({"screenshot": (matrix.root / f"{key}-{phase}.png").as_posix()})
    matrix.add(key, theme, scale, actions)
    return key, source, ref, indices, actions


def run():
    matrix = VisualMatrix("tag-picker", prefix="tag-picker-variants")
    jobs = [prepare(matrix, k) for k in ("light-1", "light-2", "dark-1", "dark-2")]
    results = matrix.run(source="examples/tag-picker/src/Variants.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def score(matrix, result, key, source, ref, indices, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in cmd for step, cmd in zip(steps, actions, strict=True))
    scale = ref["scale"]
    case = matrix.report["cases"][key] = dict(steps=len(actions), regions={}, fonts={}, maxEdge=0)
    issues = matrix.report["issues"]
    names = [size + " " + appearance for size in ("medium", "large", "extra-large")
             for appearance in ("outline", "underline", "filled-lighter", "filled-darker")]
    for phase, state in ref["phases"].items():
        path = source.parent / f"{key}-{phase}.png"
        assert state["frames"] == [digest(path)] * 5
        assert digest(source.parent / "frames" / (digest(path) + ".png")) == digest(path)
        web, native = (Image.open(p).convert("RGB") for p in (path, matrix.root / path.name))
        assert web.size == native.size == (932 * scale, 400 * scale)
        red, green, blue = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        zones = matrix.regions(path, scale, source, "/phases/" + phase)
        metrics = case["regions"][phase] = []
        index = indices[phase]
        nodes = steps[index]["elements"]

        def ordered(roles):
            return sorted((n for n in nodes if n["role"] in roles),
                          key=lambda n: edges(n["layoutBounds"])[:2])

        shells = ordered({"Generic"})
        editors = ordered({"EditableComboBox", "ComboBox"})
        arrows = ordered({"Button"})
        tags = ordered({"Option"})
        tagged = phase in ("tags", "hidden")
        assert len(shells) == len(editors) == 12 and len(tags) == (24 if tagged else 0)
        assert [row["name"] for row in state["rows"]] == names
        for i, (row, shell) in enumerate(zip(state["rows"], shells, strict=True)):
            name = row["name"]
            editor, = [n for n in editors if n["label"] == name]
            arrow, = [n for n in arrows if n["label"] == "Open " + name]
            assert editor["type"] == row["type"]
            if editor["focused"] != row["focused"]:
                issues.append([key, phase, name, "focus", editor["focused"], row["focused"]])
            if phase in ("input", "button"):
                step = steps[index + i + 1]
                if phase == "button":
                    assert step["text"] == "Pick " + name
                else:
                    assert step["semantics"]["name"] == name
                actual = {k: step["style"].get(k) for k in ("fontSize", "fontWeight", "lineHeight")}
                case["fonts"][phase + "/" + name] = actual
                if actual != row["font"]:
                    issues.append([key, phase, name, "font", actual, row["font"]])

            icon = nodes[nodes.index(arrow) + 1]
            assert icon["role"] is None and icon["type"] == "div"
            boxes = [(row["box"], shell), (row["editor"], editor), (row["icon"], icon)]
            if "expand" in row:
                boxes.append((row["expand"], arrow))
            sx, sy, sr, sb = edges(shell["layoutBounds"])
            chips = [n for n in tags if sx <= n["layoutBounds"]["x"] < sr and sy <= n["layoutBounds"]["y"] < sb]
            assert [n["label"] for n in chips] == (["Ada", "Ben"] if tagged else [])
            boxes.extend(zip(row["tags"], chips, strict=True))
            deltas = [max(abs(a-b) for a, b in zip(edges(src), edges(node["layoutBounds"])))
                      for src, node in boxes]
            case["maxEdge"] = max(case["maxEdge"], *deltas)
            if max(deltas) > 1:
                issues.append([key, phase, name, "edges", deltas])

            x, y, right, bottom = edges(row["box"])
            assert 4 <= x < right <= 928 and 4 <= y < bottom <= 396
            region = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
            hist = region.histogram()
            count = sum(hist[9:])
            cx, cy = (x+right)/2, (y+bottom)/2
            probes = [(x, cy), (right-1/scale, cy), (cx, y), (cx, bottom-1/scale), (x+5, cy)]
            flat = max(diff.getpixel((round(u*scale), round(v*scale))) for u, v in probes)
            zones.append(dict(name=name, box=[x, y, right-x, bottom-y], probes=probes))
            area = region.width * region.height
            metrics.append(dict(label=name, edges=deltas, changed=sum(hist[1:]), over8=count,
                                area=area, peak=region.getextrema()[1], flat=flat))
            if flat > 1:
                issues.append([key, phase, name, "flat", flat])
            if count * 100 > area:
                issues.append([key, phase, name, "pixels", count])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(run())
