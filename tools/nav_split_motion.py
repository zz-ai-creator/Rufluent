"""Compare split navigation geometry, hover transitions and keyboard focus."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest

NAMES = ["Budget", "Pin budget", "Drafts", "Pin drafts", "Reports", "Open reports",
         "Pin reports", "Calendar", "Open calendar", "Pin calendar"]


def check_reference(states, motion):
    assert len(states) == 35
    for i, state in enumerate(states):
        rows = state["rows"]
        assert [r["dir"] for r in rows] == ["ltr", "rtl", "ltr", "rtl"]
        buttons = [b for r in rows for b in r["buttons"]]
        assert [b["name"] for b in buttons] == NAMES
        assert [b["name"] for b in buttons if b["icon"]] == [NAMES[n] for n in (1, 3, 5, 6, 8, 9)]
        assert buttons[0]["current"] == "page" and buttons[2]["href"] == "#drafts"
        assert [b["pressed"] for b in buttons if b["pressed"] is not None] == [
            "true" if i >= 28 else "false", "true", "false"]
        focus = [] if i < 21 else [NAMES[max(0, i-24-int(i >= 28))]]
        assert [b["name"] for b in buttons if b["focused"]] == focus
        if not i:
            assert state["action"] is None and state["ms"] == 0
        elif i <= 24:
            move, sample = divmod(i-1, 4)
            assert state["ms"] == 50 * sample
            assert state["action"] == states[i-sample]["action"]
            if move < 4:
                x, y, w, h = rows[move]["buttons"][0]["box"]
                assert state["action"] == [x+w/2, y+h/2]
            else:
                assert state["action"] == ([4, 4] if move == 4 else "Tab")
            fade = [t for t in state["timing"] if t["property"] == "opacity"]
            duration = 0.01 if motion == "reduce" else 150
            assert len(fade) == [1, 2, 3, 4, 2, 1][move]
            assert all(t["duration"] == duration and t["easing"] == "cubic-bezier(0.33, 0, 0.67, 1)"
                       for t in fade)
        else:
            assert state["ms"] == 150 and state["action"] == ("Space" if i == 28 else "Tab")


def edge_error(box, expected):
    a, b, c, d = (box[k] for k in ("x", "y", "width", "height"))
    x, y, w, h = expected
    return max(abs(v) for v in (a-x, b-y, c-w, d-h, a+c-x-w, b+d-y-h))


def collect(matrix, theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    assert ref["version"] == "9.75.0" and (ref["theme"], ref["scale"], ref["motion"]) == (theme, scale, motion)
    states = ref["states"]
    check_reference(states, motion)
    actions = []
    for i, state in enumerate(states):
        if i:
            action = state["action"]
            if i > 24 or state["ms"] == 0:
                actions.append({"key": action} if isinstance(action, str) else {"pointerMove": action})
            if state["ms"]:
                actions.append({"advanceMs": 150 if i > 24 else 50})
        name = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent / name)] * 5
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion=motion)
    return key, source, states, scale, actions


def control_groups(tree, order):
    # A focused secondary button paints last. Keep its own glyph subtree
    # together and check keyboard traversal against the initial control IDs.
    indices = [n for n, el in enumerate(tree) if el["role"] in ("Button", "Link")]
    groups = {tree[start]["id"]: tree[start:end]
              for start, end in zip(indices, indices[1:] + [len(tree)])}
    assert len(indices) == len(groups) == len(order) and set(groups) == set(order)
    return [groups[identity] for identity in order]


def compare(matrix, result, key, source, states, scale, actions):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    issues = matrix.report["issues"]
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    order = [el["id"] for el in trees[0] if el["role"] in ("Button", "Link")]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        path = source.parent / f"{key}-{i}.png"
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (320*scale, 224*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        controls = [b for row in state["rows"] for b in row["buttons"]]
        bounds = []
        assert [el["label"] for el in tree if el["focused"]] == [b["name"] for b in controls if b["focused"]]
        for group, ref in zip(control_groups(tree, order), controls, strict=True):
            item, *children = group
            name = ref["name"]
            role = "Button" if ref["tag"] == "button" else "Link"
            pressed = None if ref["pressed"] is None else ref["pressed"] == "true"
            expected = (name, role, ref["tag"], ref["current"], ref["href"], ref["focused"], pressed)
            actual = tuple(item.get(k) for k in ("label", "role", "type", "current", "href", "focused", "ariaPressed"))
            if actual != expected:
                issues.append([key, i, name, "semantic", actual, expected])
            icon = ref["icon"]
            if icon:
                # The host exposes the SVG viewport as a div inside the glyph span.
                glyph, child = children[:2]
                assert glyph["type"] == "span" and child["type"] == "div" and child["accessibilityHidden"]
            else:
                child, = [el for el in children if el["text"] == name]
            for node, target in ((item, ref["box"]), (child, icon or ref["text"])):
                delta = edge_error(node["layoutBounds"], target)
                bounds.append(delta)
                if delta > 1:
                    issues.append([key, i, name, "layout", node["layoutBounds"], target])
            x, y, w, h = ref["box"]
            probes = [] if icon else [[x+w/2, y+h/2]]
            zones.append(dict(name=name, box=ref["box"], probes=probes))
            if icon:
                zones.append(dict(name=name+" icon", box=icon, probes=[]))
            if ref["current"] == "page":
                zones.append(dict(name="Current marker", box=[x-6,y+10,4,20], probes=[[x-4,y+h/2]]))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([key, i, area["name"], area["over8"], area["flatPeak"]])
        case["frames"].append(dict(viewport=viewport, peak=diff.getextrema()[1], bounds=bounds, regions=metrics))


def run():
    matrix = VisualMatrix("nav", prefix="nav-split-motion")
    jobs = [collect(matrix, t, s, m) for t in ("light", "dark") for s in (1, 2)
            for m in ("no-preference", "reduce")]
    results = matrix.run(source="examples/nav/src/SplitMotion.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
