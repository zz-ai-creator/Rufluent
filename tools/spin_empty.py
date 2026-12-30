"""Check empty, controlled, declined and reset spin values against React."""
import argparse
import json
from pathlib import Path
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")


SOURCE = "examples/spins/src/Empty.rv"


def plan(reference, theme, scale, *, pointer=False, editing=False):
    actions = ["start", "Tab", "ArrowUp", "Home", "End", "Tab", "ArrowDown", "ArrowUp", "PageUp",
               "6", "Escape", "5", "Enter", "Tab", "ArrowDown", "ArrowUp", "Tab", "ArrowDown", "Tab",
               "Enter", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "PageDown"]
    if editing:
        actions = ["start", "Tab", "6", "Enter", "5", "Escape", "4", "Tab", "7", "Tab", "ArrowUp", "Tab", "ArrowDown", "Tab", "Enter", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "ArrowDown"]
    if pointer:
        actions = ["start"]
        for button in ("Amount:up", "Pending:down", "Pending:up", "Local:down", "Free:up"):
            actions.extend([button, "hold", "release"])
    name = f"{theme}-{scale}"
    source = json.loads((reference / f"{name}.json").read_bytes())
    assert source["version"] == "9.75.0"
    states = source["states"]
    assert [s["action"] for s in states] == actions
    steps = []
    for action in actions:
        if pointer:
            if ":" in action:
                point = source["points"][action]
                steps.extend([{"pointerMove": point}, {"pointerDown": point}])
            elif action == "release":
                steps.append({"pointerUp": point})
            elif action == "hold":
                steps.append({"advanceMs": 700})
            steps.append({"advanceMs": 16})
        elif action.isdecimal():
            steps.extend([{"key": "Control+a"}, {"type": action}])
        elif action != "start":
            steps.append({"key": action})
        steps.append({"tree": True})
    return name, states, steps


def compare(result, key, states, steps, report, *, pointer=False, editing=False):
    assert len(steps) == len(result["steps"])
    assert result["ok"] and not result["requiresVm"] and result["behavior"] == "rust"
    assert len(result["steps"]) == (52 if pointer else 43 if editing else 51) and all(s["ok"] for s in result["steps"])
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    rows = report["cases"][key] = []
    events = ""
    for i, (ref, tree) in enumerate(zip(states, trees, strict=True)):
        history, = [n["text"] for n in tree if (n.get("text") or "").startswith("History ")]
        expected = "History " + "".join(f"{name}[{value}]" if value is not None else f"AT[{text}]" if name == "A" else f"T[{text}]"
                                        for name, value, text in ref["changes"]) + "."
        if history != expected:
            report["issues"].append([key, i, "history", history, expected])
        fields = sorted((n for n in tree if n["role"] in ("SpinButton", "Button")), key=lambda n: n["template"])
        assert len(fields) == 13 and fields[-1]["label"] == "Reset"
        focus = ref["focus"]
        for kind, tag, owner, disabled in focus["events"]:
            assert kind in ("focusin", "focusout") and tag in ("INPUT", "BUTTON")
            events += ("+" if kind == "focusin" else "-") + tag[0] + (owner or "_")
            if disabled:
                events += '!'
        flow, = [n["text"] for n in tree if (n.get("text") or "").startswith("Focus ")]
        if flow != f"Focus {events}.":
            report["issues"].append([key, i, "focusEvents", flow, events])
        wanted = (focus["tag"], focus["label"], focus["button"])
        actual = ("BODY", None, None)
        focused = [n for n in tree if n["focused"]]
        assert len(focused) <= 1
        if focused:
            k = fields.index(focused[0])
            if k == 12:
                actual = ("BUTTON", None, None)
            elif k % 3 == 0:
                actual = ("INPUT", fields[k]["label"], None)
            else:
                actual = ("BUTTON", fields[k-k%3]["label"], k%3-1)
        if actual != wanted:
            report["issues"].append([key, i, "activeElement", actual, wanted])
        observed = []
        for j, target in enumerate(ref["inputs"]):
            n, up, down = fields[3*j:3*j+3]
            assert n["role"] == "SpinButton" and up["label"] == "Increment value" and down["label"] == "Decrement value"
            row = dict(label=n["label"], value=n["selection"]["display"], focused=n["focused"],
                       raw=n["ariaValueNow"], text=n["valueText"], disabled=[up["disabled"], down["disabled"]],
                       ax=n["accessibleValueNow"], axText=n["accessibleValueText"])
            observed.append(row)
            if row["raw"] is None:
                assert n["valueNow"] is None
                assert row["ax"] is None and target["ax"] == 0
            for field, value in target.items():
                if field == "focused":
                    assert value == (wanted == ("INPUT", target["label"], None))
                    continue
                if row[field] != value:
                    report["issues"].append([key, i, target["label"], field, row[field], value])
        rows.append(dict(action=ref["action"], history=history, focusEvents=flow, activeElement=actual, inputs=observed))
    print(key, len(result["steps"]), len(report["issues"]))


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pointer", action="store_true")
    mode.add_argument("--editing", action="store_true")
    parser.add_argument("--spin-ax", type=Path)
    flags, argv = parser.parse_known_args()
    pointer, editing = flags.pointer, flags.editing
    matrix = VisualMatrix("spins", argv, prefix="spin-empty")
    reference, report = matrix.args.reference, matrix.report
    plans = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            job = plan(reference, theme, scale, pointer=pointer, editing=editing)
            plans[job[0]] = job
            matrix.add(job[0], theme, scale, job[2])
    for key, result in matrix.run(source=SOURCE).items():
        compare(result, *plans[key], report, pointer=pointer, editing=editing)
    matrix.finish()
    if flags.spin_ax is not None:
        from spin_projection import project_capture

        group = "spin_empty_pointer" if pointer else "spin_empty_editing" if editing else "spin_empty"
        project_capture(flags.spin_ax, group, reference, matrix.out)
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
