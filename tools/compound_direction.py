"""Compare inherited direction and wrapping of compound buttons in one host."""
from context_regions import context_bounds
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest

PHASES = ("rest", "focus", "hover", "press", "end")
FONT = ("fontSize", "fontWeight", "lineHeight")


def name(row):
    return row["title"]["text"] + " " + row["detail"]["text"]


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def centre(box):
    left, top, right, bottom = edges(box)
    return [round((left + right) / 2), round((top + bottom) / 2)]


def prepare(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / (key + ".json")
    baseline = json.loads(source.read_bytes())
    states = baseline["states"]
    assert baseline["version"] == "9.75.0" and tuple(states) == PHASES
    rows = states["rest"]["rows"]
    assert len(rows) == 8
    fonts = [row[k] for row in rows for k in ("title", "detail")]
    assert len({f["text"] for f in fonts}) == 16
    actions = [{"inspect": item["text"]} for item in fonts]
    offsets = {}
    point = centre(rows[5]["icon"])
    gestures = [[], [{"key": "Tab"}] * 5, [{"key": "Enter"}, {"pointerMove": point}],
                [{"pointerDown": point}], [{"pointerUp": point}]]
    for phase, commands, expected in zip(PHASES, gestures, ([], [], [4], [4], [4, 5]), strict=True):
        state = states[phase]
        assert state["events"] == expected
        for i, (row, first) in enumerate(zip(state["rows"], rows, strict=True)):
            assert row["dir"] == ("ltr" if i < 4 else "rtl")
            assert row["align"] == ("left" if i < 4 else "right")
            assert row["title"] == first["title"] and row["detail"] == first["detail"]
            assert (row["title"]["lines"] > 1) == (i % 4 == 2)
            assert (row["detail"]["lines"] > 1) == (i % 4 == 3)
        actions.extend(commands)
        actions.append({"assertVisible": "Events " + "".join(map(str, expected)) + "."})
        offsets[phase] = len(actions)
        actions.append({"tree": True})
        actions.extend({"inspect": name(row)} for row in rows)
        actions.append({"screenshot": (matrix.root / f"{key}-{phase}.png").as_posix()})
    matrix.add(key, theme, scale, actions)
    return key, scale, source, states, fonts, actions, offsets


def score(matrix, result, key, scale, source, states, fonts, actions, offsets):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in cmd for step, cmd in zip(steps, actions, strict=True))
    case = matrix.report["cases"][key] = dict(steps=len(actions), fonts={}, regions={}, maxEdge=0)
    issues = matrix.report["issues"]
    for item, step in zip(fonts, steps[:len(fonts)], strict=True):
        actual = {k: step["style"].get(k) for k in FONT}
        assert step["text"] == item["text"]
        actual["height"] = step["layoutBounds"]["height"]
        case["fonts"][item["text"]] = actual
        height = item["lines"] * item["lineHeight"]
        if abs(actual["height"] - height) > 1:
            issues.append([key, "rest", item["text"], "height", actual["height"], height])
        if any(actual[k] != item[k] for k in FONT):
            issues.append([key, item["text"], "font", actual, item])

    icon_ids = None
    for phase, state in states.items():
        path = source.parent / f"{key}-{phase}.png"
        assert state["frames"] == [digest(path)] * 5
        assert digest(source.parent / "frames" / (digest(path) + ".png")) == digest(path)
        web, native = (Image.open(p).convert("RGB") for p in (path, matrix.root / path.name))
        assert web.size == native.size == (448 * scale, 464 * scale)
        red, green, blue = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        zones = matrix.regions(path, scale, source, "/states/" + phase)
        index = offsets[phase]
        nodes = steps[index]["elements"]
        glyphs = [n for n in nodes if n["accessibilityHidden"] and n["type"] == "div"]
        # The focused subtree can move to the end of the paint list.
        # Bind icons once in the unfocused tree and keep those identities.
        if icon_ids is None:
            assert phase == "rest" and not any(n["focused"] for n in glyphs)
            icon_ids = [n["id"] for n in glyphs]
        by_id = {n["id"]: n for n in glyphs}
        assert len(glyphs) == len(by_id) == 6 and set(icon_ids) == by_id.keys()
        glyphs = [by_id[i] for i in icon_ids]
        metrics = case["regions"][phase] = []
        for row, step in zip(state["rows"], steps[index+1:index+9], strict=True):
            label = name(row)
            sem = step["semantics"]
            assert sem["role"] == "Button" and sem["name"] == label
            assert not sem["disabled"] and not sem["accessibilityHidden"]
            if sem["focused"] != row["focused"]:
                issues.append([key, phase, label, "focused", sem["focused"], row["focused"]])
            boxes = [(row["box"], step["layoutBounds"])]
            if row["icon"]:
                glyph = glyphs.pop(0)
                assert not glyph["role"] and not glyph["focused"]
                boxes.append((row["icon"], glyph["layoutBounds"]))
            deltas = [max(abs(a-b) for a,b in zip(edges(src), edges(dst))) for src,dst in boxes]
            case["maxEdge"] = max(case["maxEdge"], *deltas)
            if max(deltas) > 1:
                issues.append([key, phase, label, "edges", deltas])
            x, y, right, bottom = edges(row["box"])
            assert 4 <= x < right <= 444 and 4 <= y < bottom <= 460
            region = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
            hist = region.histogram()
            count = sum(hist[9:])
            cx, cy = centre(row["box"])
            probes = [(x, cy), (right-1/scale, cy), (cx, y), (cx, bottom-1/scale), (cx, y+5)]
            if row["icon"]:
                probes.append(centre(row["icon"]))
            flat = max(diff.getpixel((round(u*scale), round(v*scale))) for u,v in probes)
            zones.append(dict(name=label, box=[x, y, right-x, bottom-y], probes=probes))
            metrics.append(dict(label=label, edges=deltas, changed=sum(hist[1:]), over8=count,
                                peak=region.getextrema()[1], flat=flat))
            if flat > 1:
                issues.append([key, phase, label, "flat", flat])
            if count * 100 > region.width * region.height:
                issues.append([key, phase, label, "pixels", count])
        assert not glyphs


def run():
    matrix = VisualMatrix("compound", prefix="compound-direction")
    jobs = [prepare(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/compound/src/Direction.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job)
    matrix.finish()
    print("Profiles", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(run())
