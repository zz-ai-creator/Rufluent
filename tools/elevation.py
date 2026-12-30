"""Check elevation tokens on settled cards, images, toasts, popup panels and keyboard focus."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


PARTS = ["Apply", "Overview", "Notes", "Document", "Locked", "Tile", "Notice", "City", "Actions"]
POPUPS = {"List": "City", "Panel": "Actions"}


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", *PARTS[:3], "hover", *POPUPS, "standard", "restore"]
    assert states[0]["hashes"] == states[-1]["hashes"] != states[-2]["hashes"]
    actions, frames = [], []
    for state in states:
        name = state["name"]
        web = source.parent / f"{key}-{name}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == PARTS + ([name] if name in POPUPS else [])
        if name in PARTS[:3]:
            assert [r["name"] for r in state["rows"] if r["focus"]] == [name]
            actions.extend([{"key": "Tab"}] * (2 if name == "Apply" else 1))
        elif name == "hover" or name in POPUPS:
            target = POPUPS.get(name, "Document")
            x, y, w, h = states[0]["rows"][PARTS.index(target)]["box"]
            point = [x + w / 2, y + h / 2]
            actions.append({"pointerMove": point})
            if name in POPUPS:
                actions.extend([{"pointerDown": point}, {"pointerUp": point}])
        elif name in ("standard", "restore"):
            actions.extend([{"pointerMove": [48, 32]}, {"pointerDown": [48, 32]},
                            {"pointerUp": [48, 32]}, {"pointerMove": [1, 1]}])
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
        if name in POPUPS:
            actions.append({"key": "Escape"})
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    roles = {"Apply": "Button", "Overview": "Tab", "Notes": "Tab", "Document": "Group",
             "Locked": "Group", "Tile": "Image", "Notice": "Group", "City": "ComboBox",
             "Actions": "Button"}
    controls = [e for e in tree if e["label"] in roles and e["role"] == roles[e["label"]]]
    parts = {e["label"]: e for e in controls}
    assert len(parts) == len(controls) == len(PARTS)
    # Fluent measures the outer Dropdown. Its button is inside the bordered field.
    root, = [e for e in tree if e["template"] == parts["City"]["template"] - 2]
    assert root["type"] == "div"
    parts["City"] = root
    for e in tree:
        if e["role"] == "ListBox":
            assert "List" not in parts
            parts["List"] = e
        if e["elementId"] == parts["Actions"]["elementId"].removesuffix("-trigger"):
            assert "Panel" not in parts
            parts["Panel"] = e
    return parts


def probes(row):
    x, y, w, h = row["box"]
    return [[x + w / 2, y + 5]] if row["name"] in ("Apply", "Document", "Locked", "Tile", "Notice") else []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="elevation")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Elevation.rv")
    for job in jobs:
        steps = results[job[0]]["steps"]
        trees = [step["elements"] for step in steps if step["action"] == "tree"]
        for label, tree in zip(PARTS[:3], trees[1:4], strict=True):
            assert [item["label"] for item in tree if item["focused"]] == [label]
        score(matrix, results[job[0]], *job, size=(576, 352), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
