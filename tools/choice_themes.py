"""Compare compound tokens and provider boundaries in a single choice example host."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest


STATES = ["rest", "focus", "hover0", "press0", "hover1", "press1", "hover2", "press2",
          "hover3", "press3", "hover6", "hover7", "caption2", "caption3", "standard", "restore"]
ROLES = ["Checkbox", "Checkbox", "Switch", "Radio", "Checkbox", "Switch", "Checkbox", "Switch"]


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    ref = json.loads(source.read_bytes())
    states = ref["states"]
    assert ref["version"] == "9.75.0" and [s["name"] for s in states] == STATES
    assert states[0]["rows"] == states[-1]["rows"]
    assert states[1]["rows"][0][0]["focused"]
    assert states[0]["rows"][0][0]["fill"] != states[0]["rows"][2][0]["fill"]
    assert states[-2]["rows"][0][0]["fill"] == states[-2]["rows"][2][0]["fill"]
    assert states[-2]["rows"][1][0]["fill"] != states[0]["rows"][1][0]["fill"]
    actions = []
    for state in states:
        assert len(state["rows"]) == 4
        for row in state["rows"]:
            assert [control["role"] for control in row] == ROLES
        filename = f"{key}-{state['name']}.png"
        assert state["hashes"] == [digest(source.parent / filename)] * 5
        for action in state["actions"]:
            assert len(action) == 1 and next(iter(action)) in ("key", "pointerMove", "pointerDown", "pointerUp")
        actions.extend(state["actions"])
        actions.extend([{"advanceMs": 300}, {"tree": True},
                        {"screenshot": (matrix.root / filename).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, states, actions


def rect(box):
    return [box[key] for key in ("x", "y", "width", "height")]


def geometry(control, nodes, index):
    label = next(i for i in range(index+2, index+5) if nodes[i]["role"] == "Label")
    boxes = {}
    for name, i in (("root", index-1), ("input", index), ("indicator", index+1), ("caption", label)):
        def dimensions(box):
            x, y, width, height = rect(box)
            return x, y, width, height, x + width, y + height
        a = dimensions(control[name])
        b = dimensions(nodes[i]["layoutBounds"])
        boxes[name] = max(abs(left-right) for left, right in zip(a, b))
    return boxes


def probes(control, scale):
    x, y, width, height = rect(control["indicator"])
    # Quantize the box origin to the nearest physical edge before choosing
    # a pixel in the flat interior of a 1 CSS px checkbox stroke.
    x, y = round(x*scale)/scale, round(y*scale)/scale
    if control["role"] == "Checkbox":
        points = [[x+.5, y+height/2], [x+2, y+2]]
        if control["checked"] == "mixed":
            points.append([x+width/2, y+height/2])
        return points
    if control["role"] == "Switch":
        return [[x+10, y+height/2], [x+width-10, y+height/2]]
    return [[x+width/2, y+height/2]]


def compare(matrix, result, key, scale, source, states, actions):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(step["ok"] and step["action"] in action for step, action in zip(steps, actions, strict=True))
    trees = [step["elements"] for step in steps if step["action"] == "tree"]
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        name = state["name"]
        path = source.parent / f"{key}-{name}.png"
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (960*scale, 288*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        zones = matrix.regions(path, scale, source, f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 960, 288]))
        indices = [j for j, item in enumerate(nodes) if item["role"] in ROLES]
        controls = [control for row in state["rows"] for control in row]
        bounds, issues = {}, []
        for j, (index, control) in enumerate(zip(indices, controls, strict=True)):
            title = f"{j//8}.{control['label']}"
            node = nodes[index]
            for prop in ("label", "role", "disabled", "checked", "required", "focused"):
                if node[prop] != control[prop]:
                    issues.append([title, prop, node[prop], control[prop]])
            boxes = geometry(control, nodes, index)
            bounds[title] = boxes
            if max(boxes.values()) > 1:
                issues.append([title, "geometry", boxes])
            zones.append(dict(name=title, box=rect(control["root"])))
            zones.append(dict(name=title+".indicator", box=rect(control["indicator"]),
                              probes=probes(control, scale)))
        metrics = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics:
            if area["flagged"]:
                issues.append([area["name"], "pixels", area["over8"], area["flatPeak"]])
        case["frames"].append(dict(name=name, bounds=bounds, regions=metrics))
        matrix.report["issues"].extend([key, name, *issue] for issue in issues)


def run():
    matrix = VisualMatrix("themes", prefix="choice-themes")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Choices.rv")
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
