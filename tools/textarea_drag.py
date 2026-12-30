"""Replay Fluent Textarea corner drags using one host and no extra screenshots."""
import json
from pathlib import Path
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Enable assertions")

matrix = VisualMatrix("textareas", prefix="textarea-drag")
reference = matrix.args.reference / "drag-web.json"
web = json.loads(reference.read_bytes())
assert web["version"] == "9.75.0"
matrix.report["reference"] = digest(reference)
if matrix.args.recheck:
    original = json.loads((matrix.root / "report.json").read_bytes())
    assert original["reference"] == matrix.report["reference"]
labels = [step["inspect"] for step in json.loads(Path("examples/textareas/test.json").read_bytes())]
assert len(labels) == len(set(labels)) == 36
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        case = web["profiles"][key]
        assert [row["label"] for row in case["before"]] == labels
        steps = []
        for row in case["before"]:
            assert row["mode"] == "none"
            x = row["x"] + row["width"] - 4
            y = row["y"] + row["height"] - 4
            steps.extend([{"pointerMove": [x, y]}, {"pointerDown": [x, y]},
                          {"pointerMove": [x+12, y+10]}, {"pointerUp": [x+12, y+10]},
                          {"inspect": row["label"]}])
        assert case["steps"] == steps
        matrix.add(key, theme, scale, steps)

for key, data in matrix.run().items():
    assert data["behavior"] == "rust" and not data["requiresVm"]
    case = web["profiles"][key]
    for actual, command in zip(data["steps"], case["steps"], strict=True):
        assert actual["ok"] and list(command) == [actual["action"]]
    inspected = [s for s in data["steps"] if s["action"] == "inspect"]
    for row, step in zip(case["before"], inspected, strict=True):
        label = row["label"]
        assert step["label"] == label
        assert step["selection"]["display"] == row["value"], (key, label)
        for field in ("x", "y", "width", "height"):
            assert step["layoutBounds"][field] == row[field], (key, label, field, step["layoutBounds"], row)
    matrix.report["cases"][key] = {"steps": len(data["steps"]), "drags": len(inspected)}
matrix.finish()
