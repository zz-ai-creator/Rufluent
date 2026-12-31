"""Compare field and radio scopes and independently exercise nested defaults."""
import json
from pathlib import Path

from context_matrix import check_form_controls, verify
from visual_matrix import VisualMatrix


ROLES = {"Button": "button", "Radio": "radio", "TextInput": "textbox"}


def nested(matrix):
    # One independent run, retained with the light capture for offline replay.
    args = [str(matrix.args.cli), str(matrix.args.renderer), str(matrix.args.reference)]
    if matrix.args.recheck:
        original = json.loads((matrix.root / "report.json").read_bytes())["preflight"]["capture"]
        args.extend(["--recheck", original])
    defaults = VisualMatrix("providers", argv=args, prefix="radio-default")
    actions = json.loads(Path("examples/providers/Default.json").read_bytes())
    defaults.add("light-1", "light", 1, actions, motion="reduce")
    result = defaults.run(source="examples/providers/src/Default.rv")["light-1"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == len(actions) and all(s["ok"] for s in result["steps"])
    chosen = [sorted(n["label"] for n in step["elements"] if n["role"] == "Radio" and n["checked"])
              for step in result["steps"] if step["action"] == "tree"]
    assert chosen == [sorted(row) for row in [
        ("PDF", "Preview PDF", "Export PDF"),
        ("HTML", "Preview PDF", "Export PDF"),
        ("HTML", "Preview HTML", "Export PDF"),
        ("PDF", "Preview HTML", "Export PDF"),
        ("PDF", "Preview HTML", "Export HTML"),
        ("PDF", "Preview PDF", "Export HTML"),
    ]], chosen
    defaults.report["cases"]["light-1"] = dict(steps=len(actions), chosen=chosen)
    defaults.finish()
    return dict(capture=str(defaults.root), chosen=chosen)


def inspect(index, state, nodes, controls, check):
    assert state["counts"] == [1, 2]
    assert [b["label"] for b in state["boxes"]] == ["Change mode", "", "HTML", "PDF", "After"]
    check_form_controls(state, controls, ROLES, check)
    return {
        0: dict(control_name="Change mode"),
        1: dict(label="Input", element_id="project-field"),
        2: dict(element_id="html-option"),
        3: dict(element_id="pdf-option"),
        4: dict(control_name="After"),
    }


if __name__ == "__main__":
    verify("form-providers", "Form", 11, ROLES, inspect, advance_ms=64, panel_text=True, preflight=nested)
