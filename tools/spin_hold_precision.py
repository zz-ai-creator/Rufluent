"""Check spin requests, displayed value and raw aria-valuenow while precision changes."""
import json
from pathlib import Path
import sys

from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Assertions required")


def plan(path, theme, scale):
    ref = json.loads(path.read_bytes())
    assert (ref["version"], ref["theme"], ref["scale"]) == ("9.75.0", theme, scale)
    assert ref["browser"].startswith("159.")
    rows = ref["rows"]
    assert len(rows) == 24
    actions = []
    for name, start in (("Step", 0), ("Digits", 12)):
        states = rows[start:start+12]
        point = states[0]["action"]["pointerDown"]
        expected = []
        for ticks in ([149, 2, 148, 2, 234], [301]):
            expected.append({"pointerDown": point})
            expected.extend({"advanceMs": ms} for ms in ticks)
            expected.extend([{"pointerUp": point}, {"advanceMs": 500}])
        assert [row["action"] for row in states] == expected
        assert [len(row["requests"]) for row in states] == [1, 1, 1, 1, 2, 3, 3, 3, 4, 5, 5, 5]
        for i in (6, 10):
            assert states[i - 1]["requests"] == states[i]["requests"] == states[i + 1]["requests"]
        for row in states:
            assert row["name"] == name
            actions.extend([row["action"], {"inspect": name}, {"tree": True}])
    return rows, actions


def main():
    matrix = VisualMatrix("spins", prefix="spin-hold-precision")
    source = Path("examples/spins/src/HoldPrecision.rv")
    inputs = [source, Path("crates/rufluent/src/RSpinButton.rv")]
    plans = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            inputs.append(matrix.args.reference / f"{key}.json")
            rows, actions = plans[key] = plan(inputs[-1], theme, scale)
            matrix.add(key, theme, scale, actions)
    hashes = [digest(path) for path in inputs]
    if matrix.args.recheck:
        assert json.loads((matrix.root / "inputs.json").read_bytes()) == hashes
    results = matrix.run(source=source)
    assert [digest(path) for path in inputs] == hashes
    (matrix.out / "inputs.json").write_text(json.dumps(hashes))
    assert results.keys() == plans.keys()
    for key, (rows, actions) in plans.items():
        trace = results[key]
        assert trace["ok"] and trace["behavior"] == "rust" and not trace["requiresVm"]
        steps = trace["steps"]
        assert all(step["ok"] for step in steps)
        assert [step["action"] for step in steps] == [next(iter(a)) for a in actions]
        observed = []
        for i, row in enumerate(rows):
            sem = steps[3*i + 1]["semantics"]
            assert (sem["name"], sem["role"]) == (row["name"], "SpinButton")
            prefix = row["name"] + " ["
            text, = [e["text"] for e in steps[3*i + 2]["elements"]
                     if (e.get("text") or "").startswith(prefix)]
            assert text.endswith(",]")
            requests = [float(v) for v in text[len(prefix):-2].split(",")]
            actual = dict(value=sem["value"], raw=sem["ariaValueNow"], requests=requests)
            observed.append(actual)
            for field, value in actual.items():
                if value != row[field]:
                    matrix.report["issues"].append([key, row["name"], i, field, value, row[field]])
        matrix.report["cases"][key] = observed
    matrix.finish()
    return int(bool(matrix.report["issues"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, AssertionError, IndexError, TypeError, KeyError, ValueError, RuntimeError) as exc:
        print("Incomplete hold precision evidence", repr(exc), file=sys.stderr)
        raise SystemExit(2) from exc
