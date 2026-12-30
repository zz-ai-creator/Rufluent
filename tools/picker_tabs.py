"""Check native picker Tab order and selection while the parent changes tabindex."""
import json
from pathlib import Path

from visual_matrix import VisualMatrix, digest


def caption(nodes, trigger):
    # The accessibility value is absent before a selection. Check visible
    # text independently inside the trigger, excluding popup option rows.
    # In this fixture the trigger is followed in tree order by the
    # optional caption span and the persistent arrow span. A dialog can
    # cover the trigger, so coordinates alone cannot identify its text.
    spans = []
    for node in nodes[nodes.index(trigger) + 1:]:
        if node["type"] != "span":
            break
        spans.append(node)
    assert len(spans) in (1, 2) and not spans[-1]["text"]
    return spans[0]["text"] if len(spans) == 2 else ""


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("comboboxes", prefix="picker-tabs")
    ref = matrix.args.reference
    assert digest(Path("tools/reference/picker_tabs.jsx")) == digest(ref / "source.jsx")
    web = json.loads((ref / "reference.json").read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    keys = ["focus Toggle", "Tab", "Shift+Tab", "focus Color", "ArrowDown", "Enter", "Tab", "focus City", "ArrowDown", "Enter", "Tab", "focus Toggle"]
    for count in (3, 4, 2, 1):
        keys.extend(["Enter"] + ["Tab"] * count + ["Shift+Tab"] * count)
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
    results = matrix.run(source=Path("examples/comboboxes/src/Tabs.rv"))
    assert results.keys() == web["states"].keys()
    for key, data in results.items():
        assert data["behavior"] == "rust" and not data["requiresVm"]
        for step, action in zip(data["steps"], actions, strict=True):
            assert step["ok"] and [step["action"]] == list(action)
        rows = report["cases"][key] = []
        identities = {}
        for i, (step, expected) in enumerate(zip(data["steps"][2::3], web["states"][key], strict=True)):
            nodes = step["elements"]
            controls = {n["label"]: n for n in nodes if n["role"] in ("EditableComboBox", "ComboBox")}
            assert set(controls) == {"Color", "City", "Locked"}
            for label, node in controls.items():
                assert node["disabled"] == (label == "Locked")
                assert identities.setdefault(label, node["id"]) == node["id"]
            focused, = [n["label"] for n in nodes if n["focused"]]
            color, city = controls["Color"], controls["City"]
            actual = [focused, color["selection"]["display"], caption(nodes, city),
                      color["expanded"], city["expanded"], city["value"]]
            rows.append(actual)
            if actual != expected:
                report["issues"].append([key, i, keys[i], actual, expected])
    matrix.finish()
    print(len(actions) * len(results), "steps", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
