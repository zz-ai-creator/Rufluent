"""Exercise action rows and nested themes outside the Gallery host."""
import json

from type_matrix import score_frame
from visual_matrix import VisualMatrix, digest


STATES = {
    "rest": [],
    "outline": [{"key": "Tab"}, {"assertFocused": "Primary"}, {"key": "Enter"}, {"click": "Outline"}],
    "saveName": [{"key": "Tab"}, {"assertFocused": "Save"}, {"key": "Space"}],
    "contrast": [{"click": "Switch theme"}, {"assertVisible": "High contrast preview"}],
}
LABELS = ["Primary", "Secondary", "Outline", "Save", "Reset", "Summary", "Label color", "Switch theme"]


def layout_for(elements, rows):
    nodes = sorted(elements, key=lambda n: n["id"])
    layout = []
    assert [r["label"] for r in rows] == LABELS
    for row in rows:
        role = {"fui-Button": "Button", "fui-Textarea": "TextInput",
                "fui-Combobox": "EditableComboBox"}[row["role"]]
        i, = [i for i, n in enumerate(nodes) if n["label"] == row["label"] and n["role"] == role]
        assert nodes[i]["focused"] == row["focused"]
        if role != "Button":
            assert nodes[i]["value"] == ("Denim" if role == "EditableComboBox" else "")
            i -= 1
            assert nodes[i]["type"] == "div"
        layout.append(nodes[i]["layoutBounds"])
    return layout


def run():
    matrix = VisualMatrix("fields", prefix="form-rows")
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            steps = []
            cases[key] = []
            for state, actions in STATES.items():
                source = matrix.args.reference / f"{key}-{state}.json"
                data = json.loads(source.read_bytes())
                assert (data["version"], data["theme"], data["scale"], data["state"]) == (
                    "9.75.0", theme, scale, state)
                assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
                expected = {"rest": [], "outline": ["Outline"], "saveName": ["Save"], "contrast": ["Switch theme"]}
                assert [r["label"] for r in data["rows"] if r["focused"]] == expected[state]
                steps.extend(actions)
                cases[key].append((len(steps), source, scale, data["rows"]))
                steps.extend([{"tree": True}, {"screenshot": (matrix.root / (source.stem + ".png")).as_posix()}])
            matrix.add(key, theme, scale, steps, motion="reduce")
    results = matrix.run(source="examples/fields/src/Rows.rv")
    for key, cases_by_state in cases.items():
        steps = results[key]["steps"]
        assert len(steps) == cases_by_state[-1][0] + 2 and all(s["ok"] for s in steps)
        for i, source, scale, rows in cases_by_state:
            score_frame(matrix, source.stem, source, scale, (880, 528), rows, layout_for(steps[i]["elements"], rows))
    matrix.finish()
    print(len(matrix.report["issues"]), "issues")
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
