"""Check MenuButton interactions in the same four-profile native host."""
from context_regions import context_bounds
import argparse
import json
from PIL import Image, ImageChops

from menu_direction import text_lines
from visual_matrix import VisualMatrix, digest

SOURCE = "examples/menu-buttons/src/Availability.rv"
ACTIVATION = "examples/menu-buttons/src/Activation.rv"


def check_activation(states):
    phases = [f"{phase}{i}" for i in range(10) for phase in ("open", "hover", "press", "close")]
    assert list(states) == ["rest", *phases, "leave"]
    events = []
    for phase, state in states.items():
        index = None if phase == "rest" else 9 if phase == "leave" else int(phase[-1])
        if phase.startswith(("open", "close")):
            events.append(index)
        assert state["events"] == events
        for n, row in enumerate(state["rows"]):
            assert row["focus"] == (n == index)
            assert row["hover"] == (n == index and phase.startswith(("hover", "press", "close")))
            assert row["active"] == (n == index and phase.startswith("press"))
            expanded = n == index and phase.startswith(("open", "hover", "press"))
            assert row["expanded"] == ("true" if expanded else "false")
            assert not row["disabled"] and row["unavailable"] is None
        if phase.startswith("open"):
            key = "Space" if index % 2 else "Enter"
            assert state["actions"] == [{"pointerMove": [8, 8]}, {"key": "Tab"}, {"key": key}]
        elif phase in ("rest", "leave"):
            assert state["actions"] == ([] if phase == "rest" else [{"pointerMove": [8, 8]}])
        else:
            slot = states[f"open{index}"]["rows"][index]["icons"][index % 2]
            point = [int((slot[k] + slot[v]) / 2 + 0.5) for k, v in (("left", "right"), ("top", "bottom"))]
            op = {"hover": "pointerMove", "press": "pointerDown", "close": "pointerUp"}[phase[:-1]]
            assert state["actions"] == [{op: point}]


def check_availability(states):
    """One disabled button, ten focusable disabled buttons and one live control."""
    phases = ["rest", *(f"focus{i}" for i in range(1, 12)),
              *(f"{phase}{i}" for i in range(12) for phase in ("hover", "press")), "released"]
    assert list(states) == phases
    labels = [row["label"] for row in states["rest"]["rows"]]
    assert len(set(labels)) == len(labels) == 12
    previous = None
    focus = None
    events = []
    for phase, state in states.items():
        rows = state["rows"]
        assert [r["label"] for r in rows] == labels
        actions = []
        if phase.startswith("focus"):
            focus = int(phase[5:])
            actions = [{"key": "Tab"}, {"key": "Enter"}]
            if focus == 11:
                events.append(11)
            else:
                actions.append({"key": "Space"})
        elif phase.startswith("hover"):
            i = int(phase[5:])
            if previous is not None:
                actions.append({"pointerUp": previous})
            icon = rows[i]["icons"][i % 2]
            previous = [int((icon[a] + icon[b]) / 2 + 0.5)
                        for a, b in (("left", "right"), ("top", "bottom"))]
            actions.append({"pointerMove": previous})
        elif phase.startswith("press"):
            focus = int(phase[5:]) or None
            actions = [{"pointerDown": previous}]
        elif phase == "released":
            actions = [{"pointerUp": previous}]
            events.append(11)
        assert state["actions"] == actions, phase
        assert state["events"] == events, phase
        focused = [i for i, row in enumerate(rows) if row["focus"]]
        assert focused == ([] if focus is None else [focus]), phase


def button_indices(nodes, rows):
    indices = {n["label"]: i for i, n in enumerate(nodes) if n["role"] == "Button"}
    assert len(indices) == len(rows) == sum(n["role"] == "Button" for n in nodes)
    assert set(indices) == {r["label"] for r in rows}
    expected = [indices[r["label"]] for r in rows if r["focus"]]
    assert len(expected) <= 1 and [i for i, n in enumerate(nodes) if n["focused"]] == expected
    for index in indices.values():
        # Both fixtures place the leading icon and arrow inside aria-hidden spans.
        for offset in (1, 2, 4, 5):
            decoration = nodes[index + offset]
            assert decoration["accessibilityHidden"] and not decoration["role"]
    return indices


def collect(matrix, theme, scale, *, activation=False):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0"
    states = data["states"]
    if activation:
        check_activation(states)
    else:
        check_availability(states)
    actions = [{"inspect": row["title"]} for row in states["rest"]["rows"]]
    trees = {}
    for phase, state in states.items():
        actions.extend(state["actions"])
        trees[phase] = len(actions)
        actions.extend([{"tree": True}, {"screenshot": (matrix.root / f"{key}-{phase}.png").as_posix()}])
    matrix.add(key, theme, scale, actions)
    return key, source, states, trees, scale, len(actions), activation


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def caption(row, cy, activation):
    """A wrapped label occupies the full flex gap between the two icon margins."""
    if not activation:
        assert row["font"] == ["14px", "600", "20px"]
        return dict(x=row["text"]["x"], y=cy - 10, width=row["text"]["width"], height=20), []
    lines = text_lines(dict(fragments=row["fragments"], lines=len(row["fragments"]), box=row["text"]))
    line_height = int(row["font"][2].removesuffix("px"))
    height = line_height * len(lines)
    x, _, right, _ = edges(row["text"])
    if len(lines) > 1:
        icon, arrow = row["icons"]
        gap = 4 if line_height == 16 else 6
        x, right = ((icon["right"] + gap, arrow["left"] - 4) if row["dir"] == "ltr"
                    else (arrow["right"] + 4, icon["left"] - gap))
    return dict(x=x, y=cy - height/2, width=right - x, height=height), lines


def parts(row, activation=False):
    leading, arrow = row["icons"]
    x, y, right, bottom = edges(row["box"])
    cx, cy = (x + right) / 2, (y + bottom) / 2
    text, lines = caption(row, cy, activation)
    yield "button", row["box"], 0, [[x, cy], [right - 0.5, cy], [cx, y], [cx, bottom - 0.5], [cx, y + 4]]
    yield "icon", leading, 2, [[leading["x"] + leading["width"]/2, leading["y"] + leading["height"]/2]]
    yield "caption", text, 3, []
    yield "chevron", arrow, 5, []
    for i, line in enumerate(lines):
        yield f"line-{i}", line, None, []


def compare(matrix, result, key, source, states, trees, scale, count, activation=False):
    issues = matrix.report["issues"]
    case = matrix.report["cases"][key] = dict(steps=count, frames={})
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == count and all(step["ok"] for step in result["steps"])
    case["fonts"] = {}
    for i, row in enumerate(states["rest"]["rows"]):
        style = result["steps"][i]["style"]
        font = [style.get(k) for k in ("fontSize", "fontWeight", "lineHeight")]
        case["fonts"][row["title"]] = font
        if font != [int(v.removesuffix("px")) for v in row["font"]]:
            issues.append([key, "rest", row["title"], "font", font])
    for phase, state in states.items():
        path = source.with_name(f"{key}-{phase}.png")
        assert state["frames"] == [digest(path)] * 5
        with Image.open(path) as web, Image.open(matrix.root / path.name) as native:
            assert web.size == native.size == (460 * scale, (404 if activation else 320) * scale)
            r, g, b = ImageChops.difference(web.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        total = sum(diff.histogram()[9:])
        frame = case["frames"][phase] = dict(over8=total, regions=[])
        if total * 100 > diff.width * diff.height:
            issues.append([key, phase, "viewport", total])
        nodes = result["steps"][trees[phase]]["elements"]
        rows = state["rows"]
        buttons = button_indices(nodes, rows)
        columns = 5 if activation else 6
        assert len(rows) == 2 * columns
        expected = "Events " + "".join(map(str, state["events"])) + "."
        if nodes[-1]["label"] != expected:
            issues.append([key, phase, "history", nodes[-1]["label"], expected])
        zones = matrix.regions(path, scale, source, f"/states/{phase}/frames")
        # The event log follows the taller column with a 12px row gap.
        top = max(r["box"]["bottom"] for r in rows) + 12
        zones.append(dict(name="history", box=[20, top, 420, 20]))
        log = diff.crop(tuple(round(v * scale) for v in (16, top - 4, 444, top + 24)))
        frame["historyOver8"] = sum(log.histogram()[9:])
        if frame["historyOver8"] * 100 > log.width * log.height:
            issues.append([key, phase, "history", "pixels", frame["historyOver8"]])
        for i, row in enumerate(rows):
            title = row["title"]
            index = buttons[row["label"]]
            node = nodes[index]
            assert row["dir"] == ("ltr" if i < columns else "rtl")
            if not activation:
                assert row["disabled"] == (i == 0)
                assert row["unavailable"] == ("true" if 0 < i < 11 else None)
                assert row["expanded"] == ("true" if 6 <= i <= 10 else "false")
            assert nodes[index + 3]["label"] == title
            for field, value in (("disabled", row["disabled"] or row["unavailable"] == "true"),
                                 ("focused", row["focus"]), ("expanded", row["expanded"] == "true"),
                                 ("accessibilityHidden", False)):
                if node[field] != value:
                    issues.append([key, phase, title, field, node[field], value])
            for part, box, offset, probes in parts(row, activation):
                name = title + "/" + part
                delta = None
                if offset is not None:
                    bounds = nodes[index + offset]["layoutBounds"]
                    delta = max(abs(a-b) for a, b in zip(edges(bounds), edges(box)))
                x, y, right, bottom = edges(box)
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
                area, over = crop.width * crop.height, sum(crop.histogram()[9:])
                flat = max((diff.getpixel((int(a*scale), int(b*scale))) for a, b in probes), default=0)
                zones.append(dict(name=name, box=[x, y, box["width"], box["height"]], probes=probes))
                frame["regions"].append(dict(name=name, delta=delta, flat=flat, peak=crop.getextrema()[1],
                                             over8=over, area=area))
                for reason, value, failed in (("layout", delta, delta is not None and delta > 1), ("flat", flat, flat > 1),
                                              ("pixels", over, over * 100 > area)):
                    if failed:
                        issues.append([key, phase, name, reason, value])


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--activation", action="store_true")
    mode, args = parser.parse_known_args()
    matrix = VisualMatrix("menu-buttons", args, prefix="menu-activation" if mode.activation else "menu-availability")
    jobs = [collect(matrix, theme, scale, activation=mode.activation)
            for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ACTIVATION if mode.activation else SOURCE)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print(len(matrix.report["issues"]), "issues")
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
