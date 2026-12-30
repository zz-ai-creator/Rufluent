"""Check editor text, reflected aria-valuenow and AX projections independently."""
import argparse
import json
import struct
from pathlib import Path
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")


keys = {"Tab", "Shift+Tab", "Enter", "Escape", "Home", "End", "ArrowUp", "ArrowDown", "PageDown"}


def plan(reference, theme, scale, *, formatted=False, decimals=False):
    sequence = ["Tab", "9", "Escape", "Tab", "Shift+Tab", "ArrowUp", "1.5", "Escape",
                "ArrowDown", "-4", "Escape", "Home", "abc", "Escape", "End", "2.5", "Enter"]
    if formatted:
        sequence = ["Tab", "3.5 kg", "Enter", "  +.75m", "Enter", "2e-1 s", "Enter", "4e+", "Enter",
                    "3,25", "Enter", "abc2", "Enter", "1.25h", "ArrowUp", "2.75L", "PageDown",
                    "2.50 units", "Tab", "Shift+Tab", "-1.2deg", "Escape", "2.25V", "Enter"]
    if decimals:
        sequence = ["Tab", "-1", "0", "0.01", "0.1", "0.2", "0.25", "0.3", "1.5", "2.01", "3.14", "4.9999", "5", "6"]
    key = f"{theme}-{scale}"
    source = json.loads((reference / f"{key}.json").read_bytes())
    assert source["version"] == "9.75.0"
    states = source["states"]
    assert [s["action"] for s in states] == sequence
    actions = []
    for entry in sequence:
        if entry not in keys:
            actions.extend([{"key": "Control+a"}, {"type": entry}])
        else:
            actions.append({"key": entry})
        actions.append({"inspect": {"label": "Quantity", "role": "SpinButton"}})
    return key, states, actions


def compare(data, key, states, actions, report, *, formatted=False, decimals=False):
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(actions) and all(s["ok"] for s in data["steps"])
    samples = [s["semantics"] for s in data["steps"] if s["action"] == "inspect"]
    rows = []
    for i, (sample, state) in enumerate(zip(samples, states, strict=True)):
        assert state["raw"] == state["idl"]
        try:
            numeric = float(state["raw"])
        except ValueError:
            numeric = None
        expected = dict(value=state["value"], focused=state["focused"], valueNow=numeric,
                        ariaValueNow=state["raw"], accessibleValueNow=state["accessibleValue"],
                        accessibleValueText=state["accessibleText"])
        observed = {field: sample.get(field, "<unavailable>") for field in expected}
        rows.append(dict(action=state["action"], expected=expected, observed=observed))
        # Keep strict results even when a float32 projection explains the AX delta.
        if formatted or decimals:
            ax = observed["accessibleValueNow"]
            if isinstance(ax, (float, int)):
                rows[-1]["projectedFloat32"] = struct.unpack("<f", struct.pack("<f", ax))[0]
            if decimals:
                assert observed["valueNow"] == numeric
                assert ax == max(0.0, min(5.0, numeric))
                assert rows[-1]["projectedFloat32"] == expected["accessibleValueNow"]
        for field, value in expected.items():
            if observed[field] != value:
                report["issues"].append([key, i, field, observed[field], value])
    report["cases"][key] = dict(steps=len(actions), samples=rows)
    print(key, len(actions), len(report["issues"]), flush=True)


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--formatted", action="store_true")
    mode.add_argument("--ax-decimals", action="store_true")
    parser.add_argument("--spin-ax", type=Path)
    flags, argv = parser.parse_known_args()
    formatted, decimals = flags.formatted, flags.ax_decimals
    matrix = VisualMatrix("spins", argv, prefix="spin-edit")
    reference, report = matrix.args.reference, matrix.report
    plans = [plan(reference, theme, scale, formatted=formatted, decimals=decimals)
             for theme in ("light", "dark") for scale in (1, 2)]
    for key, _, actions in plans:
        theme, scale = key.split("-")
        matrix.add(key, theme, int(scale), actions)
    results = matrix.run()
    for job in plans:
        compare(results[job[0]], *job, report, formatted=formatted, decimals=decimals)
    matrix.finish()
    if flags.spin_ax is not None:
        from spin_projection import project_capture

        group = "spin_edit_formatted" if formatted else "spin_edit_decimals" if decimals else "spin_edit"
        project_capture(flags.spin_ax, group, reference, matrix.out)
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
