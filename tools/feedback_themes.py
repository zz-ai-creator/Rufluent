"""Compare Fluent feedback controls across live theme changes and nested providers."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from helper_controls import shot_trees
from visual_matrix import VisualMatrix, digest, static_template_order


BARS = ("Nested", "Upload", "Saved", "Space", "Retry")
SPINNERS = ("Loading", "Saving")
PARTS = (["button"] + [k + suffix for k in BARS for suffix in ("", ".bar")]
         + ["placeholder0", "placeholder1"]
         + [k + suffix for k in SPINNERS for suffix in ("", ".label", ".ring")])


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", "standard", "restore", "wave"]
    assert states[0]["hashes"] == states[2]["hashes"] != states[1]["hashes"]
    actions, frames = [], []
    for state in states:
        web = source.parent / f"{key}-{state['name']}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == PARTS
        if state["name"] in ("standard", "restore"):
            actions.extend([{"pointerMove": [136, 32]}, {"pointerDown": [136, 32]},
                            {"pointerUp": [136, 32]}, {"pointerMove": [1, 1]}])
        elif state["name"] == "wave":
            actions.append({"advanceMs": 1500})
        frames.append((web, state["rows"], len(actions)))
        actions.extend({"inspect": {"role": "ProgressBar", "label": k}} for k in BARS + SPINNERS)
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="no-preference")
    return key, scale, source, actions, frames


def find_parts(tree):
    items = static_template_order(tree)
    nodes = {n["template"]: n for n in items}
    controls = [n for n in items if n["role"] == "ProgressBar"]
    assert [n["label"] for n in controls] == list(BARS + SPINNERS)
    button, = (n for n in items if n["role"] == "Button")
    parts = {"button": button}
    for n in controls:
        name, index = n["label"], n["template"]
        parts[name] = n
        if name in BARS:
            parts[name+".bar"] = nodes[index+1]
        else:
            title, = (a for a in items if a["type"] == "span" and a["label"] == name)
            parts[name+".label"] = title
            parts[name+".ring"] = next(a for a in items if index < a["template"] < title["template"])
    # The two skeletons each have a decorative child, clipped out at time zero.
    first = parts["Retry.bar"]["template"] + 1
    assert first + 4 == parts["Loading"]["template"]
    for i in range(2):
        parts[f"placeholder{i}"] = nodes[first + 2*i]
    assert set(parts) == set(PARTS)
    return parts


def edges(box):
    x, y, w, h = box
    assert w > 0 and h > 0
    return x, y, x + w, y + h, w, h


def score(matrix, result, key, scale, source, actions, frames):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(steps) == len(actions) and all(s["ok"] for s in steps)
    trees = shot_trees(actions, steps)
    issues = matrix.report["issues"]
    case = matrix.report["cases"][key] = {}
    for i, (web, rows, start) in enumerate(frames):
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            assert a.size == b.size == (272 * scale, 320 * scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 272, 320]))
        metrics = case[web.name] = dict(layout={}, exact={})
        parts = find_parts(trees[web.name])
        expected = {row["name"]: row for row in rows}
        for j, name in enumerate(BARS + SPINNERS):
            sem = steps[start+j]["semantics"]
            value = expected[name]["value"]
            assert sem["name"] == name and sem["role"] == "ProgressBar"
            assert sem.get("valueNow") == (float(value) if value is not None else None)
        for row in rows:
            name = row["name"]
            x, y, w, h = row["box"]
            actual = parts[name]["layoutBounds"]
            native = edges([actual[k] for k in ("x", "y", "width", "height")])
            dx = max(abs(a-b) for a, b in zip(native, edges(row["box"])))
            metrics["layout"][name] = dx
            if dx > 1:
                issues.append([web.stem, name, "layout", dx])
            probes = []
            if name in BARS:
                probes.append([x + w - 12, y + h / 2])
            if name.endswith(".bar") or (name.startswith("placeholder") and i < 3):
                probes.append([x + w / 2, y + h / 2])
            zones.append(dict(name=name, box=row["box"], probes=probes))
            rect = tuple(round(v * scale) for v in (x, y, x+w, y+h))
            crop = diff.crop(rect)
            over = sum(crop.histogram()[9:])
            metrics["exact"][name] = [over, crop.getextrema()[1]]
            if over * 100 > crop.width * crop.height:
                issues.append([web.stem, name, "pixels", over])
        metrics["expanded"] = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics["expanded"]:
            if area["flagged"]:
                issues.append([web.stem, area["name"], "expanded", area["over8"], area["flatPeak"]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="feedback-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Feedback.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
