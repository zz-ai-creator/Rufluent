"""Exercise Gallery context inheritance, current pages, and keyed file cells."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios():
    actions = read(Path("apps/gallery/context-sizes.json"))
    assert len(actions) == 30
    sizes = []
    for index, step in enumerate(actions):
        sizes.append(step)
        if index in (12, 16, 20):
            assert step["assertVisible"].startswith("Viewing ")
            sizes.append({"tree": True})
        if index in (2, 6, 20, 23, 25, 29):
            if index in (25, 29):
                sizes.append({"advanceMs": 350})
            sizes.append({"screenshot": f"{index}.png"})

    actions = read(Path("apps/gallery/test.json"))
    start = actions.index({"click": "View notifications"})
    end = actions.index({"assertVisible": "Selected file Research notes"}, start)
    files = [{"click": "Cards"}, {"click": "Report details"}, {"advanceMs": 300}]
    for index, step in enumerate(actions[start:end + 1]):
        files.append(step)
        if index in (15, 19, 23):
            assert step["inspect"] == {"role": "Cell", "label": "Research notes"}
            files.extend([{"advanceMs": 32}, {"tree": True}, {"screenshot": f"{start + index}.png"}])
    contact = []
    for index, step in enumerate(read(Path("apps/gallery/contact.json"))):
        contact.append(step)
        if "tree" in step:
            contact.extend([{"advanceMs": 250}, {"screenshot": f"{index}.png"}])
    return {"size": sizes, "files": files, "contact": contact}


def element(nodes, role, label):
    match, = [n for n in nodes if n["role"] == role and n["label"] == label]
    return match


def sizes(trees, reference, key):
    assert len(trees) == 5
    web = read(reference / f"{key}.json")
    assert web["version"] == "9.75.0" and web["raster"] == "serial"
    errors = []
    for nodes, selected in zip(trees, ["Summary", "Summary", "Reports", "Quarter", "Summary"], strict=True):
        buttons = [element(nodes, "Button", name) for name in ("Reports", "Quarter", "Summary")]
        assert [b["label"] for b in buttons if b["current"] == "page"] == [selected]
        for b in buttons:
            assert b["current"] == ("page" if b["label"] == selected else None)
    for nodes, i in zip(trees[:2], (0, 2), strict=True):
        state = web["states"][i]
        assert state["hashes"] == [digest(reference / f"{key}-{i}.png")] * 5
        boxes = state["boxes"]
        people = [element(nodes, "Image", name)["layoutBounds"] for name in ("Ada Lovelace", "Grace Hopper")]
        right = people[-1]["x"] + people[-1]["width"]
        center = people[-1]["y"] + people[-1]["height"] / 2
        shapes = set()
        for node in nodes:
            box = node["layoutBounds"]
            if box["x"] <= right or box["width"] != box["height"] or not box["width"]:
                continue
            if abs(box["y"] + box["height"] / 2 - center) <= 1:
                shapes.add((box["x"], box["width"], box["height"]))
        assert len(shapes) == 3, shapes
        actual = [dict(width=w, height=h) for _, w, h in sorted(shapes)] + people
        actual.extend(element(nodes, "Button", b["label"])["layoutBounds"] for b in boxes[7:10])
        for box, j in zip(actual, [1, 2, 4, 5, 6, 7, 8, 9], strict=True):
            errors.append(max(abs(box[k] - boxes[j][k]) for k in ("width", "height")))
    assert max(errors) <= 1, errors
    return {"dimensions": len(errors), "maxError": max(errors)}


def files(trees):
    assert len(trees) == 3
    for nodes, descending in zip(trees, [False, True, False], strict=True):
        sort = element(nodes, "ColumnHeader", "File")["ariaSort"]
        assert sort == ("descending" if descending else "ascending")
        rows = []
        for labels in (("Draft", "Ada", "Today"), ("Research notes", "Grace", "Monday")):
            name, owner, date = labels
            action = "Choose " + name
            boxes = [element(nodes, "Cell", label)["bounds"]
                     for label in (name, owner, f"{date} {action}")]
            cell = boxes[-1]
            for role, label in ((None, date), ("Button", action)):
                child = element(nodes, role, label)["bounds"]
                for axis, size in (("x", "width"), ("y", "height")):
                    assert cell[axis] - 1 <= child[axis]
                    assert child[axis] + child[size] <= cell[axis] + cell[size] + 1
            assert all(b["width"] > 0 and b["height"] > 0 for b in boxes)
            assert all(abs(b["y"] - boxes[0]["y"]) <= 1 for b in boxes)
            assert all(a["x"] + a["width"] <= b["x"] + 1 for a, b in zip(boxes, boxes[1:]))
            rows.append(boxes[0]["y"])
        assert rows[0] != rows[1] and (rows[0] > rows[1]) == descending
    return {"rows": 6}


def contacts(trees):
    assert len(trees) == 5
    for index, nodes in enumerate(trees):
        required = index in (1, 2)
        missing = index == 1
        optional = element(nodes, "Radio", "Optional")
        mandatory = element(nodes, "Radio", "Required")
        assert optional["checked"] is not required and mandatory["checked"] is required
        assert mandatory["focused"] is missing
        field = element(nodes, "TextInput", "Review contact")
        assert field["elementId"] == "review-contact"
        assert field["labelledBy"] == "contact-label"
        assert field["required"] is required and field["invalid"] is missing
        assert field["value"] == ("Ada" if index == 2 else "")
        assert field["focused"] is (index == 2)
        expected = "Enter a review contact" if missing else "Who can answer questions about this project?"
        assert field["description"] == expected
        assert field["describedBy"] == ("contact-error" if missing else "contact-hint")
        alerts = [n for n in nodes if n["elementId"] == "contact-error"]
        assert len(alerts) == int(missing)
        if alerts:
            assert alerts[0]["role"] == "Alert" and alerts[0]["label"] == expected
    return {"states": len(trees)}


def check(results, reference):
    expected = {f"{theme}-{scale}-{panel}" for theme in ("light", "dark")
                for scale in (1, 2) for panel in ("size", "files", "contact")}
    assert len(results) == len(expected) and {case["id"] for case in results} == expected
    for case in results:
        key, panel = case["id"].rsplit("-", 1)
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"], case["id"]
        assert result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == {"size": 41, "files": 52, "contact": 34}[panel]
        assert all(s["ok"] for s in result["steps"])
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        if panel == "size":
            audit = sizes(trees, reference, key)
        elif panel == "files":
            audit = files(trees)
        else:
            audit = contacts(trees)
        print(case["id"], audit)


def main(cli, renderer, reference):
    out = Path(tempfile.mkdtemp(prefix="gallery-contexts-", dir="target/rust")).resolve()
    print(out, flush=True)
    jobs = []
    for panel, actions in scenarios().items():
        for theme in ("light", "dark"):
            for scale in (1, 2):
                folder = out / f"{theme}-{scale}-{panel}"
                folder.mkdir()
                steps = [dict(screenshot=(folder / s["screenshot"]).as_posix()) if "screenshot" in s else s for s in actions]
                path = folder / f"{panel}.json"
                path.write_text(json.dumps(steps), encoding="utf8")
                jobs.append(dict(id=folder.name, scale=scale, theme=theme, motion="reduce", scenario=str(path)))
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs), encoding="utf8")
    p = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--matrix", matrix, "--engine", "native",
                        "--ruvis-path", renderer, "--json"], capture_output=True)
    (out / "trace.json").write_bytes(p.stdout)
    (out / "stderr.log").write_bytes(p.stderr)
    p.check_returncode()
    check(json.loads(p.stdout)["cases"], reference)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
