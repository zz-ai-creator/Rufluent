"""Check option refresh with stable markup, automatic focus and unrelated renders."""
import json
from pathlib import Path

from visual_matrix import VisualMatrix, digest


def label(nodes, prefix):
    text, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix + " ")]
    return text


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("comboboxes", prefix="combo-revision")
    reference = matrix.args.reference / "reference.json"
    web = json.loads(reference.read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    assert web["keys"] == ["1", "ArrowDown", "b", "1", "z", "4", "1", "z", "2", "1", "3", "ArrowDown", "1", "Escape", "1"]
    assert (matrix.args.reference / "revision.jsx").read_bytes() == Path("tools/reference/combobox_revision.jsx").read_bytes()
    actions = [{"focus": "Colors"}, {"advanceMs": 32}]
    for key in web["keys"]:
        actions.extend([{"key": key}, {"advanceMs": 32}, {"tree": True}])
    for theme in ("light", "dark"):
        for scale in (1, 2):
            matrix.add(f"{theme}-{scale}", theme, scale, actions, "reduce")
    report = matrix.report
    report["reference"] = digest(reference)
    if matrix.args.recheck:
        previous = json.loads((matrix.root / "report.json").read_bytes())
        assert previous["reference"] == report["reference"]
    results = matrix.run(source=Path("examples/comboboxes/src/Revision.rv"))
    assert results.keys() == web["states"].keys()
    for name, raw in results.items():
        assert raw["behavior"] == "rust" and not raw["requiresVm"]
        for step, action in zip(raw["steps"], actions, strict=True):
            assert step["ok"] and list(action) == [step["action"]]
        trees = [s["elements"] for s in raw["steps"] if s["action"] == "tree"]
        rows = report["cases"][name] = []
        for i, (nodes, expected) in enumerate(zip(trees, web["states"][name], strict=True)):
            combo, = [n for n in nodes if n["role"] == "EditableComboBox"]
            active = combo["ariaActiveDescendant"]
            current = None
            if active is not None:
                option, = [n for n in nodes if n["role"] == "Option" and n["elementId"] == active]
                assert combo["ariaActiveDescendantId"] == option["id"]
                current = option["label"]
            row = [combo["focused"], combo["selection"]["display"], combo["expanded"],
                   current, label(nodes, "History"), label(nodes, "Status")]
            rows.append(row)
            if row != expected:
                report["issues"].append([name, i, row, expected])
    matrix.finish()
    print(len(results), "profiles", len(actions) * len(results), "steps", len(report["issues"]), "issues")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
