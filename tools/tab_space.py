"""Verify selected tab space against Fluent, including live changes and a provider."""
import json
from pathlib import Path

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest

ACTIONS = [None, "Tab", "Enter", "Enter", "Tab", "ArrowRight", "Enter", "Shift+Tab", "Enter"]
TOGGLE = "Toggle reserve"
FOCUS = [None, TOGGLE, TOGGLE, TOGGLE, "Inbox", "Workspaces", "Workspaces", TOGGLE, TOGGLE]
SIZE = (400, 248)
ROLES = {"tab": "Tab", "tablist": "TabList", "button": "Button"}


def reference(path, theme, scale):
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    assert (data["theme"], data["scale"]) == (theme, scale)
    states = data["states"]
    assert [s["action"] for s in states] == ACTIONS
    for i, state in enumerate(states):
        controls = state["controls"]
        assert [n["name"] for n in controls] == [
            TOGGLE, "Adjustable", "Inbox", "Workspaces", "Account", "Default", "Home", "Subscriptions",
            "Context", "Daily", "Announcements"]
        assert [n["name"] for n in controls if n["focused"]] == ([FOCUS[i]] if FOCUS[i] else [])
        assert [n["name"] for n in controls if n["selected"] == "true"] == [
            "Inbox" if i < 6 else "Workspaces", "Home", "Daily"]
        for c in controls:
            expected = c["role"] == "tab" and c["selected"] == "false" and (
                c["name"] == "Subscriptions" or i in (2, 8))
            assert c["reserve"] == expected
        assert state["hashes"] == [digest(path.with_name(f"{path.stem}-{i}.png"))] * 5
    assert states[1]["hashes"] == states[3]["hashes"]
    for pos in (1, 8):
        assert states[0]["controls"][pos]["box"][2] < states[2]["controls"][pos]["box"][2]
    return states


def edges(box):
    x, y, w, h = box
    return x, y, w, h, x + w, y + h


def compare(matrix, key, data, source, states, actions, scale):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert all(step["ok"] and step["action"] in cmd for step, cmd in zip(data["steps"], actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(actions), frames=[])
    trees = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        issues = []
        path = source.parent / f"{key}-{i}.png"
        boxes = matrix.regions(path, scale, source, f"/states/{i}")
        boxes.append(dict(name="viewport", box=[0, 0, *SIZE], probes=[[4, 4], [396, 244]]))
        controls = state["controls"]
        by_name = {n["label"]: n for n in tree if n["role"] in ROLES.values()}
        actual = sorted((n["role"], n["label"], n["focused"], n["selected"] if n["role"] == "Tab" else None)
                        for n in tree if n["role"] in ROLES.values() or n["focused"])
        expected = sorted((ROLES[c["role"]], c["name"], c["focused"],
                           c["selected"] == "true" if c["role"] == "tab" else None) for c in controls)
        if actual != expected:
            issues.append(["controls", actual, expected])
        errors = {}
        for c in controls:
            name = c["name"]
            x, y, w, h = c["box"]
            probes = [[x+4, y+h/2]] if c["role"] != "tablist" else []
            boxes.append(dict(name=name, box=c["box"], probes=probes))
            box = by_name.get(name, {}).get("layoutBounds")
            a = [box[k] for k in ("x", "y", "width", "height")] if box else None
            delta = max(abs(u-v) for u, v in zip(edges(a), edges(c["box"]))) if a else None
            errors[name] = delta
            if delta is None or delta > 1:
                issues.append([name, "layout", a, c["box"]])
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == tuple(v*scale for v in SIZE)
            rgb = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(*rgb[:2]), rgb[2])
        metrics = regions(dict(regions=boxes, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([area["name"], "pixels", area["over8"], area["flatPeak"]])
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)
        case["frames"].append(dict(bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("tabs", prefix="tab-space")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            path = matrix.args.reference / (key+".json")
            states = reference(path, theme, scale)
            actions = []
            for i, action in enumerate(ACTIONS):
                if action:
                    actions.append({"key": action})
                actions.extend([{"advanceMs": 500}, {"tree": True},
                                {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
            jobs[key] = path, states, actions, scale
    results = matrix.run(source="examples/tabs/src/Space.rv")
    for key, args in jobs.items():
        compare(matrix, key, results[key], *args)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
