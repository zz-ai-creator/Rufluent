"""Compare link, compound button and breadcrumb colors across keyboard and pointer states."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


LINKS = ["Read", "Show", "Terms", "Policy", "Closed", "Blocked"]
BUTTONS = ["Create", "Share", "Save", "Reply", "View", "Denied"]
NAMES = [*LINKS, *BUTTONS, "Pages", "Folder", "Page", "Files", "Home", "File"]
POINTER = [*LINKS, *BUTTONS, "Folder", "Page", "Home", "File"]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == [
        "custom", *(f"{n}-focus" for n in LINKS[:4]),
        *(f"{n}-{p}" for n in POINTER for p in ("hover", "press")), "standard", "restore"]
    assert states[0]["hashes"] != states[-2]["hashes"]
    assert states[0]["hashes"] == states[-1]["hashes"]
    actions, frames = [], []
    for state in states:
        name = state["name"]
        web = source.parent / f"{key}-{name}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if name in ("standard", "restore"):
            actions.extend([{"pointerMove": [48, 32]}, {"pointerDown": [48, 32]},
                            {"pointerUp": [48, 32]}, {"pointerMove": [1, 1]}])
        elif name.endswith("-focus"):
            assert [r["name"] for r in state["rows"] if r["focus"]] == [name.split("-")[0]]
            actions.extend([{"key": "Tab"}] * (2 if name == "Read-focus" else 1))
        elif name != "custom":
            target, phase = name.split("-")
            x, y, w, h = states[0]["rows"][NAMES.index(target)]["box"]
            point = [x + w / 2, y + h / 2]
            actions.append({"pointerMove" if phase == "hover" else "pointerDown": point})
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
        if name.endswith("-press"):
            actions.extend([{"pointerUp": point}, {"pointerMove": [1, 1]}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    controls = [e for e in tree if e["role"] in ("Navigation", "Button", "Link")
                and e["label"] != "Change palette"]
    by_name = {item["label"]: item for item in controls}
    assert len(controls) == len(NAMES) and set(by_name) == set(NAMES)
    assert {item["label"] for item in controls if item["role"] == "Navigation"} == {"Pages", "Files"}
    return by_name


def probes(row):
    x, y, width, height = row["box"]
    if row["name"] in BUTTONS:
        return [[x + width / 2, y + 5]]
    if row["name"] == "Page":
        return [[x + 15, y + height / 2]]
    return []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="command-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Commands.rv")
    for job in jobs:
        steps = results[job[0]]["steps"]
        trees = [step["elements"] for step in steps if step["action"] == "tree"]
        for label, tree in zip(LINKS[:4], trees[1:5], strict=True):
            assert [item["label"] for item in tree if item["focused"]] == [label]
        score(matrix, results[job[0]], *job, size=(608, 328), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
