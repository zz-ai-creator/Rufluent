"""Compare TagPicker list spacing, option typography and pointer states against Fluent."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from option_themes import measure
from visual_matrix import VisualMatrix, digest, static_template_order


def reference(source, theme, scale):
    doc = json.loads(source.read_bytes())
    assert (doc["version"], doc["theme"], doc["scale"]) == ("9.75.0", theme, scale)
    assert doc["viewport"] == {"width": 392, "height": 286}
    states = doc["states"]
    assert [s["name"] for s in states] == [
        "Enter", "ArrowDown", "hover0", "press0", "hover1", "press1", "hover2", "press2", "leave"]
    for state in states:
        name = state["name"]
        image = source.with_name(f"{source.stem}-{name}.png")
        assert state["hashes"] == [digest(image)]*5
        assert state["focused"]
        rows = state["rows"]
        assert [r["text"] for r in rows] == ["Ada", "Ben", "ABStudioDesign team"]
        assert [r["disabled"] for r in rows] == [False, True, False]
        assert [r["current"] for r in rows] == [name == "Enter", name != "Enter", False]
        for j, row in enumerate(rows):
            assert row["selected"] == "false"
            fg, bg = "rgb(80, 40, 0)", "rgba(0, 0, 0, 0)"
            if name == f"hover{j}":
                fg, bg = "rgb(150, 57, 0)", "rgb(255, 232, 212)"
            if name == f"press{j}":
                fg, bg = "rgb(130, 21, 51)", "rgb(255, 207, 172)"
            assert (row["fg"], row["bg"]) == (fg, bg)
        for action in state["actions"]:
            assert len(action) == 1 and next(iter(action)) in ("key", "pointerMove", "pointerDown", "pointerUp")
    return states


def compare(matrix, key, source, states, actions, scale, data):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert all(s["ok"] and [s["action"]] == list(a)
               for a, s in zip(actions, data["steps"], strict=True))
    trees = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    case = matrix.report["cases"][key] = dict(steps=len(actions), frames=[])
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        name = state["name"]
        image = source.with_name(f"{key}-{name}.png")
        zones = matrix.regions(image, scale, source, f"/states/{i}")
        zones.append(dict(name="window", box=[0, 0, 392, 286], probes=[[4, 4]]))
        errors, issues = {}, []

        def check(label, box, node, probes=()):
            zones.append(dict(name=label, box=box, probes=probes))
            error = measure(box, node["layoutBounds"])
            errors[label] = error
            if error > 1:
                issues.append([label, "geometry", error])

        nodes = static_template_order(tree)
        trigger, = [n for n in nodes if n["role"] == "ComboBox"]
        popup, = [n for n in nodes if n["role"] == "ListBox"]
        check("trigger", state["trigger"], trigger)
        x, y, w, h = state["list"]
        check("list", state["list"], popup, [[x+2, y+10]])
        assert trigger["label"] == "People" and trigger["controls"] == popup["elementId"]
        if not trigger["expanded"] or trigger["focused"] != state["focused"]:
            issues.append(["trigger", "focus"])
        options = [n for n in nodes if n["role"] == "Option"]
        for value, row, item in zip(("Ada", "Ben", "Studio"), state["rows"], options, strict=True):
            assert item["elementId"] == popup["elementId"]+"-"+value
            active = trigger["activeDescendant"] == item["elementId"]
            if (item["disabled"], item["selected"], active) != (row["disabled"], False, row["current"]):
                issues.append([value, "state", item["disabled"], item["selected"], active])
            x, y, w, h = row["box"]
            check(value, row["box"], item, [[x+w-8, y+h/2]])
            if row["media"]:
                start = nodes.index(item)
                check("media", row["media"], nodes[start+1])
                detail, = [n for n in nodes[start:] if n["text"] == "Design team"]
                check("detail", row["detail"], detail)
        with Image.open(image) as web, Image.open(matrix.root/image.name) as native:
            assert web.size == native.size == (392*scale, 286*scale)
            red, green, blue = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        metrics = regions(dict(scale=scale, regions=zones), ImageChops.lighter(red, ImageChops.lighter(green, blue)))
        issues.extend([m["name"], "pixels", m["over8"], m["flatPeak"]] for m in metrics if m["flagged"])
        matrix.report["issues"].extend([key, name, *issue] for issue in issues)
        case["frames"].append(dict(name=name, bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("tag-picker", prefix="picker-palette")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states = reference(source, theme, scale)
            actions = []
            for state in states:
                actions.extend(state["actions"])
                image = matrix.root/f"{key}-{state['name']}.png"
                actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": image.as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
            jobs[key] = source, states, actions, scale
    results = matrix.run(source="examples/tag-picker/src/Palette.rv")
    for key, job in jobs.items():
        compare(matrix, key, *job, results[key])
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
