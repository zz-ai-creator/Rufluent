"""Compare status icon, rating and message colors under public token overrides."""
import json

from theme_regions import score
from visual_matrix import VisualMatrix, digest


NAMES = ["available", "busy", "away", "offline", "unknown", "out-of-office", "blocked",
         "do-not-disturb", "Person", "neutral", "brand", "marigold", "editable",
         "info", "success", "warning", "error", "normal", "inverted"]


def plan(matrix, theme, scale):
    key = f"{theme}-{scale}"
    source = matrix.args.reference / f"{key}.json"
    record = json.loads(source.read_bytes())
    states = record["states"]
    assert record["version"] == "9.75.0" and record["browser"].startswith("159.")
    assert [s["name"] for s in states] == ["custom", "standard", "restore"]
    assert states[0]["hashes"] == states[-1]["hashes"] != states[1]["hashes"]
    actions, frames = [], []
    for state in states:
        web = source.parent / f"{key}-{state['name']}.png"
        assert state["hashes"] == [digest(web)] * 5
        assert [r["name"] for r in state["rows"]] == NAMES
        if frames:
            actions.extend([{"pointerMove": [48, 32]}, {"pointerDown": [48, 32]},
                            {"pointerUp": [48, 32]}, {"pointerMove": [1, 1]}])
        frames.append((web, state["rows"]))
        actions.extend([{"advanceMs": 500}, {"tree": True}, {"screenshot": (matrix.root / web.name).as_posix()}])
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, source, actions, frames


def find_parts(tree):
    parts = [e for e in tree if e["role"] == "Group" and e["label"] in NAMES]
    assert len(parts) == len(NAMES) and {e["label"] for e in parts} == set(NAMES)
    return {e["label"]: e for e in parts}


def probes(row):
    if row["name"] in NAMES[13:]:
        x, y, width, height = row["box"]
        return [[x + width / 2, y + 6], [x + width - 10, y + height - 6]]
    return []


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    matrix = VisualMatrix("themes", prefix="status-themes")
    jobs = [plan(matrix, theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
    results = matrix.run(source="examples/themes/src/Status.rv")
    for job in jobs:
        score(matrix, results[job[0]], *job, size=(608, 512), find_parts=find_parts, probes=probes)
    matrix.finish()
    print("Issues", len(matrix.report["issues"]), matrix.report["issues"][:2])
    raise SystemExit(int(bool(matrix.report["issues"])))
