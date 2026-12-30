"""Compare the five Fluent button appearances with distinct theme colors per state."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = [f"{prefix}{i}" for prefix in ("Plain", "On", "Off") for i in range(5)]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    expected = [f"{name}-{phase}" for name in NAMES[:10] for phase in ("hover", "press")]
    assert [s["name"] for s in states] == ["rest", *expected, "end"]
    assert states[0]["hashes"] == states[-1]["hashes"]
    actions, frames = [], []
    for state in states:
        name = state["name"]
        web = source.parent / f"{key}-{name}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if name == "end":
            actions.append({"pointerMove": [1, 1]})
        elif name != "rest":
            label, phase = name.split("-")
            x, y, w, h = states[0]["rows"][NAMES.index(label)]["box"]
            center = [x + w / 2, y + h / 2]
            actions.append({"pointerMove" if phase == "hover" else "pointerDown": center})
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
        if name.endswith("-press"):
            actions.append({"pointerUp": center})
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    controls = [item for item in tree if item["type"] == "button"]
    by_name = {item["label"]: item for item in controls}
    assert len(controls) == len(NAMES) and set(by_name) == set(NAMES)
    return by_name


def probes(row):
    x, y, width, _ = row["box"]
    return [row["icon"], [x + width / 2, y + 4]]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="button-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Buttons.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job, size=(560, 152), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
