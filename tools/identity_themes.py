"""Check the Fluent identity palettes and their consumers across provider changes."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from helper_controls import shot_trees
from visual_matrix import VisualMatrix, digest, static_template_order


AVATARS = ["Ada Lovelace", "Bob King", "Ella Webb", "Jan Liu", "Chris Park", "Joe Lake", "Joy Lane"]
BADGES = ["Nested", "Brand", "7", "Ready", "Alert", "Wait"]
NAMES = ["Change palette", *AVATARS[:4], *BADGES, *AVATARS[4:]]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", "standard", "restore"]
    assert states[0]["hashes"] == states[2]["hashes"] != states[1]["hashes"]
    actions, frames = [], []
    for state in states:
        web = source.parent / f"{key}-{state['name']}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if frames:
            actions.extend([{"pointerMove": [180, 32]}, {"pointerDown": [180, 32]},
                            {"pointerUp": [180, 32]}, {"pointerMove": [1, 1]}, {"advanceMs": 500}])
        frames.append((web, state["rows"]))
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, scale, source, actions, frames


def find_parts(tree):
    items = static_template_order(tree)
    button, = [n for n in items if n["role"] == "Button" and n["label"] == NAMES[0]]
    avatars = [n for n in items if n["role"] == "Image"]
    assert [n["label"] for n in avatars] == AVATARS
    badges = []
    for label in BADGES:
        i, = [i for i, n in enumerate(items) if n["type"] == "span" and n["label"] == label]
        box, text, stroke = items[i-1:i+2]
        assert box["type"] == stroke["type"] == "div"
        assert stroke["accessibilityHidden"] and not text["accessibilityHidden"]
        assert box["layoutBounds"] == stroke["layoutBounds"]
        badges.append(box)
    return dict(zip(NAMES, [button, *avatars[:4], *badges, *avatars[4:]], strict=True))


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
    for i, (web, rows) in enumerate(frames):
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            assert a.size == b.size == (360 * scale, 248 * scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 360, 248]))
        metrics = case[web.name] = dict(layout={}, exact={})
        parts = find_parts(trees[web.name])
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
            if name in AVATARS:
                probes.append([x + w / 2, y + 4])
            if name in BADGES:
                probes.append([x + w / 2, y + 3])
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
    matrix = VisualMatrix("themes", prefix="identity-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Identity.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
