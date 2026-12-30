"""Compare field borders against focus_lines.cjs --pointer or --hover."""
import argparse
import json

from focus_lines import FIELDS, ORDER, compare, frame_name
from visual_matrix import VisualMatrix, digest


def scenario(source, root, theme, scale, hover):
    data = json.loads(source.read_bytes())
    assert (data["version"], data["theme"], data["scale"]) == ("9.75.0", theme, scale)
    assert data["viewport"] == {"width": 368, "height": 408}
    states = iter(data["states"])
    actions = []

    def record(phase):
        state = next(states)
        assert state["phase"] == phase
        if hover:
            assert state["active"] is None and state["target"] == name
        else:
            assert state["active"] == name and "target" not in state
        assert tuple(row["label"] for row in state["fields"]) == FIELDS
        label = name.removeprefix("Open ")
        assert [r["label"] for r in state["fields"] if r["focused"]] == ([] if hover else [label])
        field, = (row for row in state["fields"] if row["label"] == label)
        assert field["box"][:2] == [x, y]
        image = source.with_name(f"{source.stem}-{frame_name(state)}.png")
        assert state["hashes"] == [digest(image)] * 5
        actions.extend([{"advanceMs": 600}, {"tree": True}, {"screenshot": (root / image.name).as_posix()}])

    for name in FIELDS if hover else ORDER:
        if not hover:
            actions.extend([{"key": "Tab"}, {"advanceMs": 600}])
        field, = (row for row in data["states"][0]["fields"] if row["label"] == name.removeprefix("Open "))
        x, y, _, _ = field["box"]
        point = [x + 100, y + 16]
        actions.append({"pointerMove": point})
        record("hover")
        if not hover and name not in ("Format", "Open Color"):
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
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--hover", action="store_true")
    opts, args = parser.parse_known_args()
    matrix = VisualMatrix("fields", args, prefix="field-hover" if opts.hover else "focus-pointer")
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / f"{key}.json"
            states, actions = scenario(source, matrix.root, theme, scale, opts.hover)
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
