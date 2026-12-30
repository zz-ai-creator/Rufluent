"""Compare NavCategoryItem and the live clipping of a variable number of subitems."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest, static_template_order


SECTIONS = (("Files", "ltr", ["Drafts", "Published"]), ("Projects", "rtl", ["Current", "Shared", "Archive"]))


def check_reference(states, reduced):
    times = (0, 1) if reduced else (0, 50, 75, 100, 125, 150, 200)
    schedule = []
    for section in range(2):
        schedule.append((section, False, None))
        schedule.extend((section, opened, ms) for opened in (True, False) for ms in times)
    assert [(s["section"], s["open"], s["ms"]) for s in states] == schedule
    for state in states:
        section, opened, ms = state["section"], state["open"], state["ms"]
        timing = {t["property"]: (t["duration"], t["easing"]) for t in state["timing"]}
        if ms is None:
            assert not timing
        else:
            angle = "0.33, 0, 0.67, 1" if opened else "0.9, 0.1, 1, 0.2"
            assert timing.pop("rotate") == (1 if reduced else 150, f"cubic-bezier({angle})")
            assert timing == dict.fromkeys(("opacity", "maxHeight", "spacing"),
                                           (1 if reduced else 200, "cubic-bezier(0.8, 0, 0.2, 1)"))
        for n, (row, (title, direction, names)) in enumerate(zip(state["rows"], SECTIONS, strict=True)):
            assert (row["name"], row["dir"], row["focused"]) == (title, direction, section == n)
            assert row["expanded"] == ("true" if n == section and opened else "false")
            assert row["slot"][2:] == [20, 20]
            mounted = n == section and ms is not None and (opened or ms < times[-1])
            assert [item["name"] for item in row["items"]] == (names if mounted else [])
            assert bool(row["group"]) == mounted
            height = row["tail"][1] - sum(row["header"][1::2])
            assert abs(height - (row["group"][3] if mounted else 0)) < 0.02
            if mounted:
                assert abs(height - sum(el["box"][3] for el in row["items"]) * row["opacity"]) < 0.03


def collect(matrix, theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert ref["version"] == "9.75.0" and (ref["theme"], ref["scale"], ref["motion"]) == (theme, scale, motion)
    states = ref["states"]
    check_reference(states, motion == "reduce")
    actions = []
    for i, state in enumerate(states):
        ms = state["ms"]
        if ms is None or ms == 0:
            actions.append({"key": "Tab" if ms is None else "Enter"})
        else:
            actions.append({"advanceMs": ms - states[i-1]["ms"]})
        name = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, states, scale, actions


def box_error(item, expected):
    a, b, c, d = (item["layoutBounds"][k] for k in ("x", "y", "width", "height"))
    x, y, w, h = expected
    return max(abs(v) for v in (a-x, b-y, c-w, d-h, a+c-x-w, b+d-y-h))


def geometry(tree, rows, zones):
    buttons = static_template_order(node for node in tree if node["role"] == "Button")
    assert [node["label"] for node in tree if node["focused"]] == [row["name"] for row in rows if row["focused"]]
    boxes = {}
    expected_order = []
    for row, (_, _, names) in zip(rows, SECTIONS, strict=True):
        name = row["name"]
        expected_order.append(name)
        header, = [el for el in buttons if el["label"] == name]
        tail, = [el for el in tree if el["elementId"] == name.lower()+"-end"]
        assert header["expanded"] == (row["expanded"] == "true")
        boxes[name] = box_error(header, row["header"])
        boxes[name+" end"] = box_error(tail, row["tail"])
        x, y, w, h = row["header"]
        bottom = row["tail"][1]
        for child in row["items"]:
            if child["box"][1] < bottom - 1:
                expected_order.append(child["name"])
                item, = [el for el in buttons if el["label"] == child["name"]]
                boxes[child["name"]] = box_error(item, child["box"])
        zones.extend([
            dict(name=name, box=row["header"], probes=[[x+w/2, y+h/2]]),
            dict(name=name+" icon", box=row["slot"]),
            dict(name=name+" reveal", box=[x, y+h, w, h*len(names)]),
            dict(name=name+" end", box=row["tail"], probes=[[x+w/2, bottom+6]]),
        ])
    assert [node["label"] for node in buttons] == expected_order
    return boxes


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
            assert web.size == native.size == (540*scale, 212*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        boxes = geometry(tree, state["rows"], zones)
        # Keep the full reveal and tail for clipping and leakage checks. Also give
        # each visible button its own budget, using the same visibility decision
        # as geometry and the natural DOM box even during a partial reveal.
        for row in state["rows"]:
            for item in row["items"]:
                if item["name"] in boxes:
                    _, top, _, height = item["box"]
                    zones.append(dict(name=item["name"], box=item["box"],
                                      visibleHeight=min(height, row["tail"][1] - top)))
        for name, error in boxes.items():
            if error > 1:
                issues.append([key, i, name, "layout", error])
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([key, i, area["name"], area["over8"], area["flatPeak"]])
        case["frames"].append(dict(viewport=viewport, peak=diff.getextrema()[1], boxes=boxes, regions=metrics))


def run():
    matrix = VisualMatrix("nav", prefix="nav-category")
    jobs = [collect(matrix, t, s, m) for t in ("light", "dark") for s in (1, 2)
            for m in ("no-preference", "reduce")]
    results = matrix.run(source="examples/nav/src/CategoryMotion.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
