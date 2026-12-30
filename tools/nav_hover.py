"""Check simultaneous incoming and outgoing navigation row backgrounds."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest

NAMES = ["Calendar", "Home", "Apps", "Settings"]


def check_reference(states):
    assert len(states) == 16
    assert states[0]["hashes"] == states[-1]["hashes"]
    for i, state in enumerate(states):
        rows = state["rows"]
        assert [row["name"] for row in rows] == NAMES
        assert [row["tag"] for row in rows] == ["button", "button", "a", "a"]
        assert [row["dir"] for row in rows] == ["ltr", "ltr", "rtl", "rtl"]
        assert [row["href"] for row in rows] == [None, None, "#apps", "#settings"]
        assert [row["current"] for row in rows] == [None, "page", None, "false"]
        for row in rows:
            assert row["duration"] == "0.1s" and row["timing"] == "cubic-bezier(0, 0, 1, 1)"
        if not i:
            assert state["point"] is None and state["ms"] == 0
            continue
        move, sample = divmod(i - 1, 3)
        assert state["ms"] == 50 * sample
        assert sorted(state["active"]) == [[n, 100] for n in (move - 1, move) if 0 <= n < 4]
        px, py = state["point"]
        hits = [n for n, row in enumerate(rows) for x, y, w, h in [row["box"]]
                if x <= px < x + w and y <= py < y + h]
        assert hits == ([move] if move < 4 else [])
        if sample == 1:
            for n, _ in state["active"]:
                assert len({s["rows"][n]["color"] for s in states[i-1:i+2]}) == 3


def collect(matrix, theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert ref["version"] == "9.75.0" and (ref["theme"], ref["scale"], ref["motion"]) == (theme, scale, motion)
    states = ref["states"]
    check_reference(states)
    actions = []
    for i, state in enumerate(states):
        if i:
            actions.append({"advanceMs": 50} if state["ms"] else {"pointerMove": state["point"]})
        name = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, states, scale, actions


def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        path = source.parent / f"{key}-{i}.png"
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (320*scale, 228*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        items = [n for n, el in enumerate(tree) if el["role"] in ("Button", "Link")]
        bounds = []
        for pos, row in zip(items, state["rows"], strict=True):
            item, text = tree[pos:pos+2]
            name = row["name"]
            assert item["type"] == row["tag"] and item["role"] == {"a":"Link", "button":"Button"}[row["tag"]]
            assert item["href"] == row["href"] and item["current"] == row["current"] and text["text"] == name
            box = item["layoutBounds"]
            x, y, w, h = row["box"]
            a, b, c, d = (box[k] for k in ("x", "y", "width", "height"))
            delta = max(abs(v) for v in (a-x, b-y, c-w, d-h, a+c-x-w, b+d-y-h))
            bounds.append(delta)
            if delta > 1 or (text["layoutBounds"]["x"] > a+c/2) != (row["dir"] == "rtl"):
                issues.append([key, i, name, "layout", box])
            probes = [[x+w/2, y+h/2]]
            if row["current"] == "page":
                zones.append(dict(name="Current marker", box=[x-6,y+10,4,20], probes=[[x-4,y+h/2]]))
            zones.append(dict(name=name, box=row["box"], probes=probes))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([key, i, area["name"], area["over8"], area["flatPeak"]])
        case["frames"].append(dict(viewport=viewport, peak=diff.getextrema()[1], bounds=bounds, regions=metrics))
    if digest(matrix.root / f"{key}-0.png") != digest(matrix.root / f"{key}-15.png"):
        issues.append([key, "restore"])


def run():
    matrix = VisualMatrix("nav", prefix="nav-hover")
    jobs = [collect(matrix, t, s, m) for t in ("light", "dark") for s in (1, 2)
            for m in ("no-preference", "reduce")]
    results = matrix.run(source="examples/nav/src/Hover.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
