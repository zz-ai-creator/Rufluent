"""Compare Fluent precision inference and number display at exponent boundaries."""
import json
from pathlib import Path

from visual_matrix import VisualMatrix, digest


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("spins", prefix="spin-precision")
    ref = matrix.args.reference
    source = Path("tools/reference/spin_precision.jsx")
    assert digest(source) == digest(ref / "source.jsx")
    web = json.loads((ref / "reference.json").read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    actions = []
    for name in ("Auto", "Mantissa", "Boundary", "Small", "Negative", "Huge", "Normal"):
        for action in ({"focus": name}, {"key": "ArrowUp"}, {"key": "ArrowDown"}):
            actions.extend([action, {"advanceMs": 32}, {"inspect": {"role": "SpinButton", "label": name}}])
    for theme in ("light", "dark"):
        for scale in (1, 2):
            matrix.add(f"{theme}-{scale}", theme, scale, actions, "reduce")
    report = matrix.report
    report["reference"] = digest(ref / "reference.json")
    if matrix.args.recheck:
        assert json.loads((matrix.root / "report.json").read_bytes())["reference"] == report["reference"]
    results = matrix.run(source=Path("examples/spins/src/Precision.rv"))
    assert results.keys() == web["states"].keys()
    fields = ["name", "value", "valueNow", "focused"]
    for key, data in results.items():
        assert data["behavior"] == "rust" and not data["requiresVm"]
        for step, action in zip(data["steps"], actions, strict=True):
            assert step["ok"] and [step["action"]] == list(action)
        rows = report["cases"][key] = []
        for i, (step, expected) in enumerate(zip(data["steps"][2::3], web["states"][key], strict=True)):
            actual = [step["semantics"][field] for field in fields]
            rows.append(actual)
            for field, a, b in zip(fields, actual, expected, strict=True):
                if a != b:
                    report["issues"].append([key, i, expected[0], field, a, b])
    matrix.finish()
    print(len(actions) * len(results), "steps", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
