"""Compare Fluent option tokens, checkmarks and keyboard focus across provider boundaries."""
import json
from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest, static_template_order


NAMES = ["rest", "single", "multiple", "nested", "hover0", "press0", "hover3", "press3",
         "hover4", "hover5", "press5", "hover8", "press8", "standard", "restore"]


def reference(path, theme, scale):
    data = json.loads(path.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    states = data["states"]
    assert [s["name"] for s in states] == NAMES
    assert states[0]["lists"] == states[-1]["lists"]
    assert states[0]["lists"][2]["fill"] != states[-2]["lists"][2]["fill"]
    for i, state in enumerate(states):
        assert state["hashes"] == [digest(path.with_name(f"{path.stem}-{NAMES[i]}.png"))] * 5
        assert [(v["name"], v["role"]) for v in state["lists"]] == [
            ("Single", "listbox"), ("Multiple", "menu"), ("Nested", "menu")]
        for j, owner in enumerate(state["lists"]):
            rows = owner["rows"]
            assert [r["label"] for r in rows] == ["Planning", "Review", "Archive"]
            assert [r["disabled"] for r in rows] == [False, True, False]
            assert [r["selected"] for r in rows] == [True, j > 0, False]
            if i in (1, 2, 3):
                assert owner["focused"] == (j == i-1)
        if state["name"] != "standard":
            selected = state["lists"][1]["rows"][0]
            assert selected["fill"] == "rgb(166, 66, 16)" and selected["icon"] == "rgb(255, 255, 191)"
        for action in state["actions"]:
            assert len(action) == 1 and next(iter(action)) in ("key", "pointerMove", "pointerDown", "pointerUp")
    return states


def measure(box, native):
    x, y, w, h = box
    a, b, u, v = (native[k] for k in ("x", "y", "width", "height"))
    return max(abs(x-a), abs(y-b), abs(w-u), abs(h-v), abs(x+w-a-u), abs(y+h-b-v))


def compare(matrix, key, source, states, actions, scale, data):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert all(s["ok"] and [s["action"]] == list(a)
               for a, s in zip(actions, data["steps"], strict=True))
    trees = [s["elements"] for s in data["steps"] if s["action"] == "tree"]
    case = matrix.report["cases"][key] = dict(steps=len(actions), frames=[])
    for i, (state, tree) in enumerate(zip(states, trees, strict=True)):
        name = state["name"]
        nodes = static_template_order(tree)
        image = source.with_name(f"{key}-{name}.png")
        zones = matrix.regions(image, scale, source, f"/states/{i}")
        zones.append(dict(name="window", box=[0, 0, 652, 240], probes=[[4, 4]]))
        errors, issues = {}, []

        def check(label, box, node, probes=()):
            zones.append(dict(name=label, box=box, probes=probes))
            error = measure(box, node["layoutBounds"])
            errors[label] = error
            if error > 1:
                issues.append([label, "geometry", error])

        button, = [n for n in nodes if n["role"] == "Button"]
        check("switch", state["button"], button)
        starts = [j for j, n in enumerate(nodes) if n["role"] in ("ListBox", "Menu")]
        for j, (a, b, info) in enumerate(zip(starts, starts[1:]+[len(nodes)], state["lists"], strict=True)):
            group = nodes[a:b]
            owner = group[0]
            tag = info["name"]
            assert owner["label"] == tag and owner["role"].lower() == info["role"]
            x, y, w, h = info["box"]
            check(tag, info["box"], owner, [[x+2, y+10]])
            k, = [k for k, n in enumerate(group) if n["role"] == "Group"]
            check(tag+"-group", info["group"], group[k])
            check(tag+"-title", info["title"], group[k+1])
            assert group[k+1]["label"] == "Today"
            line = info["group"][1]+info["group"][3]-5
            zones.append(dict(name=tag+"-divider", box=[x, line, w, 1], probes=[[x+w/2, line]]))
            rows = [k for k, n in enumerate(group) if n["role"] in ("MenuItemCheckbox", "Option")]
            active = owner["activeDescendant"]
            title = group[rows["ABC".index(active.rsplit("-", 1)[-1])]]["label"] if active else None
            if owner["focused"] != info["focused"] or title != info["active"]:
                issues.append([tag, "focus", owner["focused"], title, info["focused"], info["active"]])
            for k, row in zip(rows, info["rows"], strict=True):
                item = group[k]
                assert item["label"] == row["label"] and item["role"] == ("MenuItemCheckbox" if j else "Option")
                part = tag+"-"+row["label"]
                if item["checked" if j else "selected"] != row["selected"] or item["disabled"] != row["disabled"]:
                    issues.append([part, "state"])
                x, y, w, h = row["box"]
                check(part, row["box"], item, [[x+w-8, y+h/2]])
                x, y, _, _ = row["mark"]
                check(part+"-check", row["mark"], group[k+1], [[x, y+8], [x+3, y+3]] if j else [])
        with Image.open(image) as web, Image.open(matrix.root/image.name) as native:
            assert web.size == native.size == (652*scale, 240*scale)
            red, green, blue = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        metrics = regions(dict(scale=scale, regions=zones), ImageChops.lighter(red, ImageChops.lighter(green, blue)))
        issues.extend([m["name"], "pixels", m["over8"], m["flatPeak"]] for m in metrics if m["flagged"])
        matrix.report["issues"].extend([key, name, *issue] for issue in issues)
        case["frames"].append(dict(name=name, bounds=errors, regions=metrics))


def run():
    matrix = VisualMatrix("listboxes", prefix="option-themes")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states = reference(source, theme, scale)
            actions = []
            for state in states:
                actions.extend(state["actions"])
                file = matrix.root/f"{key}-{state['name']}.png"
                actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": file.as_posix()}])
            matrix.add(key, theme, scale, actions, motion="reduce")
            jobs[key] = source, states, actions, scale
    results = matrix.run(source="examples/listboxes/src/Palette.rv")
    for key, job in jobs.items():
        compare(matrix, key, *job, results[key])
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
