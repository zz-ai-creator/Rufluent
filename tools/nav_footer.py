"""Compare navigation and generic separators next to a flexible spacer during resize."""
import json

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest

HEIGHTS = [384, 604, 264, 384]
NAMES = ["Home", "Local", "Navigation separator", "Settings",
         "Files", "Online", "Flexible separator", "Profile"]


def reference(path, theme, scale):
    data = json.loads(path.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    assert (data["theme"], data["scale"]) == (theme, scale)
    states = data["states"]
    assert [s["height"] for s in states] == HEIGHTS
    for i, state in enumerate(states):
        controls = state["controls"]
        assert [n["role"] for n in controls] == ["button", "span", "separator", "button"] * 2
        assert [n["name"] for n in controls] == ["Home", "Local", "", "Settings", "Files", "Online", "", "Profile"]
        assert [controls[k]["grow"] for k in (2, 6)] == ["0", "1"]
        assert controls[2]["box"][3] == 1
        assert controls[6]["box"][3] - states[0]["controls"][6]["box"][3] == (state["height"]-HEIGHTS[0])/2
        assert state["hashes"] == [digest(path.with_name(f"{path.stem}-{i}.png"))] * 5
    assert states[0] == states[-1]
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
        height = state["height"]
        boxes.append(dict(name="viewport", box=[0, 0, 400, height], probes=[[4, 4], [396, height-4]]))
        dividers = sorted((n for n in tree if n["role"] == "Separator"), key=lambda n: n["layoutBounds"]["x"])
        buttons = [n["label"] for n in tree if n["role"] == "Button"]
        if len(dividers) != 2 or sorted(buttons) != ["Files", "Home", "Profile", "Settings"]:
            issues.append(["roles", len(dividers), buttons])
        errors = {}
        for k, (name, c) in enumerate(zip(NAMES, state["controls"], strict=True)):
            x, y, w, h = c["box"]
            if c["role"] == "separator":
                nodes = dividers[k//4:k//4+1]
                probes = []
            else:
                nodes = [n for n in tree if n["label"] == name and (
                    n["role"] == "Button" if c["role"] == "button" else n["type"] == "span")]
                probes = [[x+4, y+h/2]]
            boxes.append(dict(name=name, box=c["box"], probes=probes))
            box = nodes[0]["layoutBounds"] if len(nodes) == 1 else None
            a = [box[k] for k in ("x", "y", "width", "height")] if box else None
            delta = max(abs(u-v) for u, v in zip(edges(a), edges(c["box"]))) if a else None
            errors[name] = delta
            if delta is None or delta > 1:
                issues.append([name, "layout", a, c["box"]])
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (400*scale, height*scale)
            rgb = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
            diff = ImageChops.lighter(ImageChops.lighter(*rgb[:2]), rgb[2])
        metrics = regions(dict(regions=boxes, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([area["name"], "pixels", area["over8"], area["flatPeak"]])
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)
        case["frames"].append(dict(bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("nav", prefix="nav-footer")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 1.25, 1.5, 2):
            key = f"{theme}-{scale}"
            path = matrix.args.reference / (key+".json")
            states = reference(path, theme, scale)
            actions = []
            for i, height in enumerate(HEIGHTS):
                actions.append({"setViewport": {"width": 400, "height": height, "scale": scale}})
                actions.extend([{"advanceMs": 500}, {"tree": True},
                                {"screenshot": (matrix.root / f"{key}-{i}.png").as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
            jobs[key] = path, states, actions, scale
    results = matrix.run(source="examples/nav/src/Footer.rv")
    for key, args in jobs.items():
        compare(matrix, key, results[key], *args)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
