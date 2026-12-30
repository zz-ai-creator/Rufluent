"""Compare held and released field borders against focus_lines.cjs --pointer."""
import json

from focus_lines import FIELDS, ORDER, compare, frame_name
from visual_matrix import VisualMatrix, digest


def scenario(source, root, theme, scale):
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 368, "height": 408}
    states = iter(data["states"])
    actions = []

    def record(phase):
        state = next(states)
        assert state["active"] == name and state["phase"] == phase
        assert tuple(row["label"] for row in state["fields"]) == FIELDS
        field, = (row for row in state["fields"] if row["focused"])
        assert field["label"] == name.removeprefix("Open ")
        assert field["box"][:2] == [x, y]
        image = source.with_name(f"{source.stem}-{frame_name(state)}.png")
        assert state["hashes"] == [digest(image)] * 5
        actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (root / image.name).as_posix()}])

    for name in ORDER:
        actions.extend([{"key": "Tab"}, {"advanceMs": 600}])
        field, = (row for row in data["states"][0]["fields"] if row["label"] == name.removeprefix("Open "))
        x, y, _, _ = field["box"]
        point = [x + 100, y + 16]
        actions.append({"pointerMove": point})
        record("hover")
        if name not in ("Format", "Open Color"):
            actions.append({"pointerDown": point})
            record("down")
            actions.append({"pointerUp": point})
            if name == "Color":
                actions.append({"key": "Escape"})
        actions.append({"pointerMove": [4, 4]})
        record("out")
    assert next(states, None) is None
    return data["states"], actions


def run():
    matrix = VisualMatrix("fields", prefix="focus-pointer")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states, actions = scenario(source, matrix.root, theme, scale)
            jobs[key] = source, states, scale, actions
            matrix.add(key, theme, scale, actions, motion="reduce")
    results = matrix.run(source="examples/fields/src/FocusLines.rv")
    for key, job in jobs.items():
        compare(matrix, key, *job, results[key])
    matrix.finish()
    print("Cases", len(jobs), "issues", len(matrix.report["issues"]))
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
