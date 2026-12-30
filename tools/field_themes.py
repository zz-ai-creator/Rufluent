"""Compare shared editor surfaces and field text across theme and hover changes."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = ["Invalid", "Warning", "Success", "Notes", "Required", "Locked", "Outline", "Filled", "Disabled", "Search", "Inactive", "Memo", "Options", "Fixed", "Number", "Frozen", "List", "Entry", "Area"]
HOVER = ["Outline", "Disabled", "Search", "Number", "Options", "Entry", "List", "Notes"]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", *HOVER, "standard", "restore"]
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
        elif name in HOVER:
            x, y, w, h = states[0]["rows"][NAMES.index(name)]["box"]
            actions.append({"pointerMove": [x + w / 2, y + h / 2]})
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    controls = [item for item in tree if item["role"] == "Group" and item["label"] in NAMES]
    by_name = {item["label"]: item for item in controls}
    assert len(controls) == len(NAMES) and set(by_name) == set(NAMES)
    return by_name


def probes(row):
    x, y, width, _ = row["box"]
    if row["name"] in ("Required", "Locked", "Invalid", "Notes", "Warning", "Success"):
        return []
    return [[x + width / 2, y], [x + width / 2, y + 4], [x + width / 2, y + row["box"][3] - 1]]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="field-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Fields.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job, size=(832, 480), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
