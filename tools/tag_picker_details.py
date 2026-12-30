"""Tag picker option slots in paired LTR and RTL providers."""
import json
from PIL import Image, ImageChops

from visual_matrix import VisualMatrix, digest, region_from_crop

ENTRY = "examples/tag-picker/src/Details.rv"
KEYS = ("Tab", "Enter", *("ArrowDown",)*4, "Enter", "Escape")*2
VALUES = ("Ada", "Ben", "Studio", "Cleo", "Alex", "Guest")


def collect(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 728, "height": 472}
    states = data["states"]
    actions = []
    for i, (state, press) in enumerate(zip(states, KEYS, strict=True)):
        side, step = divmod(i, 8)
        opened = 1 <= step <= 6
        assert state["action"] == press
        assert state["dir"] == (("ltr", "rtl")[side] if opened else None)
        assert state["requests"] == ["Requested " + ("Alex" if i >= t else "None") for t in (6, 14)]
        rows = state["rows"]
        assert len(rows) == (6 if opened else 0)
        if opened:
            assert [len(r["parts"]) for r in rows] == [5, 4, 3, 5, 5, 2]
            assert [r["disabled"] for r in rows] == [False, False, False, True, False, False]
            assert all(r["selected"] == "false" for r in rows)
            assert state["triggers"][side]["active"] == rows[min(step-1, 4)]["text"]["title"]
        file = f"{key}-{i}.png"
        assert state["hashes"] == [digest(source.parent/file)] * 5
        actions.extend([{"key": press}, {"advanceMs": 600}, {"tree": True},
                        {"screenshot": (matrix.root/file).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, source, states, actions, scale


def compare(matrix, result, key, source, states, actions, scale):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(step["ok"] and step["action"] in action
               for step, action in zip(result["steps"], actions, strict=True))
    trees = [step["elements"] for step in result["steps"] if step["action"] == "tree"]
    issues = matrix.report["issues"]
    frames = matrix.report["cases"][key] = []
    for i, (state, nodes) in enumerate(zip(states, trees, strict=True)):
        file = f"{key}-{i}.png"
        web = source.parent/file
        with Image.open(web) as a, Image.open(matrix.root/file) as b:
            assert a.size == b.size == (728*scale, 472*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        viewport = sum(diff.histogram()[9:])
        if viewport*100 > diff.width*diff.height:
            issues.append([key, i, "viewport", viewport])
        frame = dict(viewport=viewport, regions=[])
        frames.append(frame)
        manifest = matrix.regions(web, scale, source, f"/states/{i}")

        def check(name, box, node):
            x, y, w, h = box
            layout = node["layoutBounds"]
            dx, dy = layout["x"] - x, layout["y"] - y
            delta = max(abs(dx), abs(dy), abs(dx+layout["width"]-w), abs(dy+layout["height"]-h))
            stats = dict(name=name, delta=delta, flat=[])
            for pad, prefix in ((3, "inner_"), (4, "")):
                bounds = (x-pad, y-pad, x+w+pad, y+h+pad)
                crop = diff.crop(tuple(round(v*scale) for v in bounds))
                stats[prefix+"area"] = crop.width*crop.height
                stats[prefix+"over8"] = sum(crop.histogram()[9:])
            stats["peak"] = crop.getextrema()[1]
            manifest.append(region_from_crop(name, bounds, [], round_at_scale=scale))
            frame["regions"].append(stats)
            if (delta > 1 or stats["over8"]*100 > stats["area"]
                    or stats["inner_over8"]*100 > stats["inner_area"]):
                issues.append([key, i, name, stats])

        def equal(label, actual, expected):
            if actual != expected:
                issues.append([key, i, label, actual, expected])

        ordered = sorted(nodes, key=lambda n: n["template"])
        triggers = [n for n in ordered if n["role"] == "ComboBox"]
        lists = [n for n in ordered if n["role"] == "ListBox"]
        rows = [n for n in ordered if n["role"] == "Option"]
        roles = sorted([n["role"].lower(), n["label"], n["focused"], n["disabled"], n["accessibleSelected"]]
                       for n in triggers+lists+rows)
        equal("accessibility", roles, sorted(state["ax"]))
        equal("requests", [n["text"] for n in ordered if n["type"] == "text"
                           and n["text"].startswith("Requested ")], state["requests"])
        assert len(lists) == int(bool(state["list"]))
        popup = None
        if lists:
            popup = lists[0]["elementId"]
            assert popup
            check("list", state["list"], lists[0])
        ids = {r["text"]["title"]: f"{popup}-{v}" for r, v in zip(state["rows"], VALUES)}
        for trigger, expected in zip(triggers, state["triggers"], strict=True):
            name = expected["name"]
            check(name, expected["box"], trigger)
            equal(name+"-state", [trigger["label"], trigger["focused"], trigger["expanded"],
                                  trigger["controls"], trigger["activeDescendant"]],
                  [name, expected["focus"], expected["expanded"],
                   popup if expected["expanded"] else None, ids.get(expected["active"])])
        for j, (row, expected) in enumerate(zip(rows, state["rows"], strict=True)):
            tag = VALUES[j]
            end = next(n["template"] for n in ordered if n["template"] > row["template"]
                       and (n["role"] == "Option" or n["type"] == "text"))
            children = [n for n in ordered if row["template"] < n["template"] < end]
            text = expected["text"]
            equal(tag+"-option", [row["elementId"], row["disabled"], row["selected"]],
                  [ids[text["title"]], expected["disabled"], False])
            parts = {"row": row}
            if "media" in text:
                parts.update(media=children[0], avatar=children[1])
                assert text["media"] == text["avatar"]
            labels = [n for n in children if n["type"] == "span" and n["text"]]
            names = [k for k in ("avatar", "title", "detail") if k in text]
            equal(tag+"-text", [n["text"] for n in labels], [text[k] for k in names])
            for slot, label in zip(names, labels, strict=True):
                if slot != "avatar":
                    parts[slot] = label
            for slot, box in expected["parts"].items():
                check(tag+"-"+slot, box, parts[slot])


def run():
    matrix = VisualMatrix("tag-picker", prefix="tag-details")
    jobs = [collect(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source=ENTRY)
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
