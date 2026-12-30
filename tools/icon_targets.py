"""Compare Fluent and Rust icon target sizing, activation and adjacent labels."""
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops

import ruvis_pin
from gallery_pixels import regions
from visual_matrix import VisualMatrix, digest


BUTTONS = ["Small", "Medium", "Large", "Wide", "Text"]
SOURCE = "examples/button-icons/src/Targets.rv"
LABELS = ["Default icon", "Sized icon"]
ACTIONS = ["start", "Tab", "Tab", "Tab", "Tab", "Space", "move", "down", "up",
           "click", "click", "click", "move"]
POINTS = [None]*6 + [[170, 46]]*3 + [[210, 46], [166, 46], [215, 46], [436, 180]]
HITS = [0, 0, 0, 0, 0, 1, 1, 1, 2, 3, 3, 3, 3]


def reference(states):
    assert [s["action"] for s in states] == ACTIONS
    assert [s["at"] for s in states] == POINTS
    assert [s["hits"] for s in states] == HITS
    for s in states:
        buttons = s["buttons"]
        assert [b["label"] for b in buttons] == BUTTONS
        assert [b["box"][2:] for b in buttons] == [[n, n] for n in (24, 32, 40, 45)] + [[96, 32]]
        assert [b["svg"][2:] for b in buttons[:4]] == [[n, n] for n in (20, 20, 24, 20)]
        assert not any(a["role"] == "image" for a in s["ax"])
        assert [(a["name"], a["focused"]) for a in s["ax"] if a["role"] == "button"] == [
            (b["label"], b["focused"]) for b in buttons]
        assert [g["label"] for g in s["groups"]] == LABELS
        for g, size in zip(s["groups"], [14, 21], strict=True):
            assert g["icon"][2:] == g["svg"][2:] == [size, size]
            assert g["text"][0] == g["icon"][0] + size + 8


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    src = matrix.args.reference / (key + ".json")
    data = json.loads(src.read_bytes())
    assert data["version"] == "9.75.0"
    states = data["states"]
    reference(states)
    actions, starts = [], []
    for i, state in enumerate(states):
        png = f"{key}-{i}.png"
        assert state["hashes"] == [digest(src.parent/png)] * 5
        op, pt = state["action"], state["at"]
        if op == "click":
            actions.extend([{cmd: pt} for cmd in ("pointerMove", "pointerDown", "pointerUp")])
        elif pt:
            actions.append({"pointer" + op.capitalize(): pt})
        elif op != "start":
            actions.append({"key": op})
        actions.append({"advanceMs": 300})
        starts.append(len(actions))
        actions.append({"tree": True})
        actions.extend({"inspect": name} for name in BUTTONS + LABELS)
        actions.append({"screenshot": (matrix.root/png).as_posix()})
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, src, scale, states, actions, starts


def box(node):
    return [node["layoutBounds"][k] for k in ("x", "y", "width", "height")]


def caption_style(view, parent, child):
    # The accessible button wins the inspect lookup. Resolve the anonymous
    # span's font for every default-size state in both themes instead.
    button, caption = view["nodes"][parent], view["nodes"][child]
    assert button["source_tag"] == "button"
    assert caption["parent"] == parent and caption["source_tag"] == "span"
    assert caption["bindings"]["runs"] == [[0, "Text"]]
    lookup = {tuple(key): index for key, index in caption["lookup"]}
    fonts = set()
    for (group, _, state), index in button["lookup"]:
        if state & ~button["mask"]:
            continue
        inherited = caption["inherited"][index]
        variant = lookup[group, inherited, 0]
        style = view["styles"][caption["styles"][variant]]
        run, = style["runs"]
        assert run[:2] == [style["size"], style["weight"]]
        fonts.add((style["size"], style["weight"], style["line"]))
    (size, weight, line), = fonts
    return dict(fontSize=size, fontWeight=weight, lineHeight=line)


def measure(state, tree, inspected, issues, view):
    errors = {}

    def exact(name, attribute, got, want):
        if got != want:
            issues.append([name, attribute, got, want])

    def layout(name, node, wanted):
        x, y, w, h = actual = box(node)
        a, b, width, height = wanted
        delta = max(map(abs, (x-a, y-b, w-width, h-height, x+w-a-width, y+h-b-height)))
        errors[name] = delta
        if delta > 1:
            issues.append([name, "layout", actual, wanted])
        if name == "Wide":
            exact(name, "target", [w, h], [45, 45])

    def font(name, style, expected):
        for field, key in (("fontSize", "size"), ("fontWeight", "weight"), ("lineHeight", "lineHeight")):
            exact(name, field, style.get(field), expected[key])

    nodes = sorted((n for n in tree if n["template"] is not None), key=lambda n:n["template"])
    buttons = [i for i, n in enumerate(nodes) if n["type"] == "button"]
    exact("buttons", "names", [nodes[i]["label"] for i in buttons], BUTTONS)
    exact("focus", "focused", [n["label"] for n in nodes if n["focused"]],
          [b["label"] for b in state["buttons"] if b["focused"]])
    exact("icons", "exposed", [n["label"] for n in nodes
          if n["role"] in ("Image", "Img") and not n["accessibilityHidden"]], [])
    for pos, row in zip(buttons, state["buttons"]):
        name = row["label"]
        step = inspected[name]
        sem = step["semantics"]
        exact(name, "semantics", [sem["role"], sem["name"], sem["accessibilityHidden"], sem["disabled"]],
              ["Button", name, False, False])
        for key, attr in (("hover", "hover"), ("active", "pressed"), ("focused", "focused")):
            exact(name, key, sem[attr], row[key])
        layout(name, nodes[pos], row["box"])
        if row["icon"]:
            for j, part in enumerate(["icon", "svg"], 1):
                exact(name+" "+part, "decorative", nodes[pos+j]["accessibilityHidden"], True)
                layout(name+" "+part, nodes[pos+j], row[part])
        else:
            label, = [n for n in nodes if n["text"] == name]
            style = caption_style(view, nodes[pos]["template"], label["template"])
            font(name, style, row["font"])
            exact(name, "captionHeight", box(label)[3], row["font"]["lineHeight"])
            for field, value in style.items():
                if step["style"].get(field) is not None:
                    exact(name, field, step["style"][field], value)
    for row in state["groups"]:
        name = row["label"]
        pos, = [i for i, n in enumerate(nodes) if n["text"] == name]
        for j, part in enumerate(["box", "icon", "svg", "text"]):
            layout(name+" "+part, nodes[pos-3+j], row[part])
        for icon in nodes[pos-2:pos]:
            exact(name, "decorative", icon["accessibilityHidden"], True)
        font(name, inspected[name]["style"], row["font"])
    count, = [n for n in nodes if (n["text"] or "").startswith("Hits ")]
    exact("count", "clicks", count["text"], f"Hits {state['hits']}")
    layout("count", count, [24, 138, 400, 20])
    return errors


def areas(state):
    zones = [dict(name="viewport", box=[0, 0, 448, 192], probes=[[8, 8]]),
             dict(name="count", box=[24, 138, 400, 20])]
    for b in state["buttons"]:
        x, y, w, h = b["box"]
        probes = [[x+w/2, y+0.5], [x+w/2, y+h-0.5], [x+0.5, y+h/2],
                  [x+w-0.5, y+h/2], [x+w/2, y+4]]
        zones.append(dict(name=b["label"], box=b["box"], probes=probes))
    for row in [*state["buttons"][:4], *state["groups"]]:
        x, y, w, h = row["svg"]
        zones.append(dict(name=row["label"]+" svg", box=row["svg"], probes=[[x+w/2, y+h/2]]))
        if "text" in row:
            zones.append(dict(name=row["label"]+" text", box=row["text"]))
    return zones


def score(matrix, results, view, key, src, scale, states, actions, starts):
    result = results[key]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(steps), frames=[])
    for i, (state, start) in enumerate(zip(states, starts, strict=True)):
        issues = []
        inspected = dict(zip(BUTTONS + LABELS, steps[start+1:start+8], strict=True))
        errors = measure(state, steps[start]["elements"], inspected, issues, view)
        path = src.parent / f"{key}-{i}.png"
        with Image.open(path) as web, Image.open(matrix.root/path.name) as native:
            assert web.size == native.size == (448*scale, 192*scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        zones = matrix.regions(path, scale, src, f"/states/{i}")
        zones.extend(areas(state))
        metrics = regions(dict(regions=zones, scale=scale), ImageChops.lighter(r, ImageChops.lighter(g, b)))
        for row in metrics:
            if row["flagged"]:
                issues.append([row["name"], "pixels", row["over8"], row["flatPeak"]])
        case["frames"].append(dict(bounds=errors, regions=metrics))
        matrix.report["issues"].extend([key, i, *issue] for issue in issues)


def run():
    matrix = VisualMatrix("button-icons", prefix="icon-targets")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 1.25, 1.5, 2)]
    emitted = matrix.root / "targets.emit.json"
    if not matrix.args.recheck:
        before = digest(Path(SOURCE))
        data = subprocess.check_output([matrix.args.cli, "emit", "-p", matrix.package,
                                        SOURCE, "--engine", "native", "--json"],
                                       env=ruvis_pin.environment(matrix.args.renderer))
        if before != digest(Path(SOURCE)):
            raise ValueError("Example changed during emit")
        emitted.write_bytes(data)
    matrix.files.append(emitted)
    results = matrix.run(source=SOURCE)
    view = json.loads(emitted.read_bytes())["view"]
    matrix.report["captionEvidence"] = dict(source="compiled variants and measured line box",
                                            sha256=digest(emitted))
    for job in jobs:
        score(matrix, results, view, *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
