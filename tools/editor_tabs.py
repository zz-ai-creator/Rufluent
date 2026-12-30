"""Check native editor Tab order and edits while the parent changes tabindex."""
import json
from pathlib import Path

from visual_matrix import VisualMatrix, digest


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("inputs", prefix="editor-tabs")
    ref = matrix.args.reference
    assert digest(Path("tools/reference/editor_tabs.jsx")) == digest(ref / "source.jsx")
    web = json.loads((ref / "reference.json").read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    keys = ["focus Toggle", "Tab", "Shift+Tab", "focus Name", "a", "Tab", "focus Memo", "b", "Tab", "focus Count", "ArrowUp", "Tab", "focus Toggle", "Enter", "Tab", "Tab", "Tab", "ArrowDown", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Enter", "Tab"]
    actions = []
    for key in keys:
        command = {"focus": key[6:]} if key.startswith("focus ") else {"key": key}
        actions.extend([command, {"advanceMs": 32}, {"tree": True}])
    for theme in ("light", "dark"):
        for scale in (1, 2):
            matrix.add(f"{theme}-{scale}", theme, scale, actions, "reduce")
    report = matrix.report
    report["reference"] = digest(ref / "reference.json")
    if matrix.args.recheck:
        assert json.loads((matrix.root / "report.json").read_bytes())["reference"] == report["reference"]
    results = matrix.run(source=Path("examples/inputs/src/Tabs.rv"))
    assert results.keys() == web["states"].keys()
    for key, data in results.items():
        assert data["behavior"] == "rust" and not data["requiresVm"]
        for step, action in zip(data["steps"], actions, strict=True):
            assert step["ok"] and [step["action"]] == list(action)
        rows = report["cases"][key] = []
        identities = {}
        for i, (step, expected) in enumerate(zip(data["steps"][2::3], web["states"][key], strict=True)):
            nodes = step["elements"]
            labels = ("Name", "Memo", "Count", "Disabled", "After")
            controls = {n["label"]: n for n in nodes if n.get("label") in labels}
            assert set(controls) == set(labels)
            for label, node in controls.items():
                assert node["disabled"] == (label == "Disabled")
                assert identities.setdefault(label, node["id"]) == node["id"]
            focused, = [n["label"] for n in nodes if n["focused"]]
            values = [controls[label]["selection"]["display"] for label in labels[:3]]
            history, = [n["text"] for n in nodes if (n.get("text") or "").startswith("Model ")]
            actual = [focused, *values, history]
            rows.append(actual)
            if actual != expected:
                report["issues"].append([key, i, keys[i], actual, expected])
    matrix.finish()
    print(len(actions) * len(results), "steps", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
