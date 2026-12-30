"""Score live Fluent theme changes on ranges, including the disabled rim and ticks."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from helper_controls import shot_trees
from slider_geometry import compare_parts
from visual_matrix import VisualMatrix, digest


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == [
        "custom", "focus", "standard", "restore", "hover", "press", "release", "leave"]
    assert states[1]["hashes"] == states[3]["hashes"] != states[2]["hashes"]
    actions, frames = [], []
    for s in states:
        if s["action"]:
            actions.append(s["action"])
        assert [r["label"] for r in s["rows"]] == ["Level", "Small", "Locked", "Nested"]
        web = source.parent / f"{key}-{s['name']}.png"
        assert s["hashes"] == [digest(web)] * 5
        frames.append((s["rows"], web, len(actions)))
        actions.extend({"inspect": {"label": r["label"], "role": "Slider"}} for r in s["rows"])
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def score(matrix, result, key, scale, source, actions, frames):
    issues = matrix.report["issues"]
    case = matrix.report["cases"][key] = {}
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(actions) == len(steps) and all(s["ok"] for s in steps)
    trees = shot_trees(actions, steps)
    for i, (rows, web, start) in enumerate(frames):
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            assert a.size == b.size == (272 * scale, 224 * scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        metrics = compare_parts(trees[web.name], rows, scale, diff, zones, issues, web.stem)
        case[web.name] = metrics
        extra = []
        for index, row in enumerate(rows):
            sem = steps[start+index]["semantics"]
            label = row["label"]
            expected = dict(name=label, role="Slider", focused=row["focused"],
                            disabled=row["disabled"], valueNow=row["value"])
            for field, value in expected.items():
                if sem.get(field) != value:
                    issues.append([web.stem, label, field, sem.get(field), value])
            box = row["root"]
            rail = row["rail"]
            cy = rail["y"] + rail["height"] / 2
            probes = [[rail["x"] + 12, cy], [rail["x"] + rail["width"] - 12, cy]]
            if label in ("Level", "Nested"):
                # Second 1px tick on the authored 10% repeating track.
                probes.append([rail["x"] - 1 + (rail["width"] + 2) * .2 - 1, cy])
            if label == "Level" and i in (1, 2, 3):
                probes.append([box["x"] + 2, cy])
            extra.append(dict(name=label, box=[box[k] for k in ("x", "y", "width", "height")], probes=probes))
        zones.extend(extra)
        for area in regions(dict(regions=extra, scale=scale), diff):
            metrics["pixels"].append(area)
            if area["flagged"]:
                issues.append([web.stem, area["name"], "pixels", area["over8"], area["flatPeak"]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("sliders", prefix="slider-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/sliders/src/Palette.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
