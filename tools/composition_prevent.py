"""Check how preventDefault affects an IME session in three editors in one native matrix."""
from itertools import product
from pathlib import Path
import json
import sys

from combobox_interleave import line
from visual_matrix import VisualMatrix, digest


ENTRY = Path("examples/comboboxes/tests/CompositionPrevent.rv")
SCENARIOS = ("caretCommit", "caretCancel", "rangeCommit", "rangeCancel")
MODES = ("none", "compositionstart", "compositionupdate", "beforeinput", "input", "compositionend")
LABELS = {"input": "Line", "textarea": "Area", "combo": "Colors"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def standard_issues(scenario, mode, trace, states):
    """Check the native IME contract independently of Chrome's injected input."""
    require(scenario in SCENARIOS and mode in MODES, "Unknown composition case")
    selected = "l" if scenario.startswith("range") else ""
    suffix = "" if selected else "l"
    final = "" if scenario.endswith("Cancel") else "你"
    veto = mode == "compositionstart"
    initial = ["Bl", False, selected, 1]
    snapshots = [initial]
    expected = [["compositionstart", None, selected, None, True, "Bl", 1, 1 + len(selected), False, veto]]
    if veto:
        # The renderer suppresses the rest of this session. End must still fire once.
        expected.append(["compositionend", None, "", None, False, "Bl", 1, 1 + len(selected), False, False])
        snapshots.extend([initial] * 3)
    else:
        prior = selected
        for i, data in enumerate(("n", "ni", final)):
            before = ["B" + prior + suffix, 1, 1 + len(prior), False, False]
            value = "B" + data + suffix
            after = [value, 1 + len(data), 1 + len(data), False, False]
            expected.extend([
                ["compositionupdate", None, data, None, False, *before],
                ["beforeinput", "insertCompositionText", data, True, False, *before],
                ["input", "insertCompositionText", data, True, False, *after],
            ])
            if i == 2:
                expected.append(["compositionend", None, data, None, False, *after])
                snapshots.append([value, False, "", 1 + len(data)])
            else:
                # The tree carries the committed selection while the event uses display offsets.
                snapshots.append([value, True, selected, 1])
            prior = data
    issues = []
    if trace != expected:
        issues.append(["events", trace, expected])
    if states != snapshots:
        issues.append(["editor", states, snapshots])
    return issues


def trace_rows(text):
    require(not text or text.endswith("|"), "Truncated event log")
    rows = []
    for record in text.split("|")[:-1]:
        fields = [None if s == "~" else s for s in record.split(":")]
        require(len(fields) == 10, "Malformed event")
        for i in (3, 4, 8, 9):
            fields[i] = {"true": True, "false": False, None: None}[fields[i]]
        for i in (6, 7):
            if fields[i] is not None:
                fields[i] = int(fields[i])
        rows.append(fields)
    return rows


def actions(widget, scenario, mode):
    move = "Shift+ArrowLeft" if scenario.startswith("range") else "ArrowLeft"
    final = {"cancel": True} if scenario.endswith("Cancel") else {"commit": "你"}
    return [
        {"click": mode}, {"focus": LABELS[widget]}, {"key": "B"}, {"key": "l"}, {"key": move},
        {"tree": True}, {"ime": {"preedit": "n"}}, {"tree": True},
        {"ime": {"preedit": "ni"}}, {"tree": True}, {"ime": final}, {"tree": True},
    ]


def reference(path):
    """The two plain controls run once. The React example runs at all four profiles."""
    cases, hashes = {}, {}
    version = None
    for theme, scale in product(("light", "dark"), (1, 2)):
        profile = f"{theme}-{scale}"
        file = path / (profile + ".json")
        hashes[file.name] = digest(file)
        obj = json.loads(file.read_bytes())
        if version is None:
            version = obj["browser"]
        require(version and obj["browser"] == version and obj["version"] == "9.75.0", "Mixed versions")
        widgets = LABELS if profile == "light-1" else ("combo",)
        keys = list(product(widgets, SCENARIOS, MODES))
        require(list(obj["cases"]) == ["-".join(k) for k in keys], f"Incomplete group {profile}")
        for widget, scenario, mode in keys:
            key = f"{widget}-{scenario}-{mode}"
            row = obj["cases"][key]
            require(len(row["states"]) == 4 and all(len(s) == 5 for s in row["states"]), key)
            require(row["trace"] and all(len(e) == 10 for e in row["trace"]), key)
            require(row["trace"][0][0] == "compositionstart", key)
            cases[profile + "-" + key] = (theme, scale, widget, scenario, mode, row)
    return cases, {"browser": version, "hashes": hashes}


def observe(result, widget, scenario, mode, scale):
    require(result["engine"] == "native" and result["ok"], "Unexpected execution mode")
    require(result["behavior"] == "rust" and not result["requiresVm"] and result["backend"] == "ruvis",
            "Expected native Rust execution")
    snapshots, lengths, events = [], [], []
    for step, cmd in zip(result["steps"], actions(widget, scenario, mode), strict=True):
        require(step["ok"] and [step["action"]] == list(cmd), "Unexpected action")
        if step["action"] != "tree":
            continue
        require(step["scale"] == scale and (step["width"], step["height"]) == (780, 640), "Unexpected viewport")
        nodes = step["elements"]
        require(line(nodes, "Mode") == mode, "Listener selection failed")
        editor, = [n for n in nodes if n.get("focused")]
        require(editor["label"] == LABELS[widget], "Unexpected focused element")
        selection = editor["selection"]
        snapshots.append([selection[k] for k in ("display", "composing", "text", "caret")])
        rows = trace_rows(line(nodes, "Trace"))
        require(rows[:len(events)] == events, "Event history changed")
        lengths.append(len(rows))
        events = rows
    return events, snapshots, lengths


def score(cases, results):
    require(list(cases) == list(results), "Native matrix and reference differ")
    details, browser, native = {}, [], []
    for key, (_, scale, widget, scenario, mode, ref) in cases.items():
        events, states, lengths = observe(results[key], widget, scenario, mode, scale)
        issues = standard_issues(scenario, mode, events, states)
        wanted = [0, 2, 2, 2] if mode == "compositionstart" else [0, 4, 7, 11]
        if lengths != wanted:
            issues.append(["event counts by step", lengths, wanted])
        if issues:
            native.append([key, issues])
        differences = []
        if events != ref["trace"]:
            differences.append("events")
        if [s[0] for s in states] != [s[0] for s in ref["states"]] or not all(s[3] for s in ref["states"]):
            differences.append("display or focus")
        if differences:
            browser.append([key, differences])
        details[key] = dict(events=events, states=states, lengths=lengths)
    return dict(cases=details, issues=browser, nativeIssues=native)


def main():
    # The shared verifier uses assertions and must run with them enabled.
    from combobox_batch import sources

    matrix = VisualMatrix("comboboxes", prefix="ime-prevent")
    args = matrix.args
    cases, baseline = reference(args.reference)
    pins = dict(reference=baseline, inputs=sources(args.renderer.resolve()), fixture=digest(ENTRY))
    if args.recheck:
        old = json.loads((matrix.root / "report.json").read_bytes())
        require(old["evidence"] == pins and old["cli"] == matrix.report["cli"], "Recorded inputs changed")
    for key, (theme, scale, widget, scenario, mode, _) in cases.items():
        matrix.add(key, theme, scale, actions(widget, scenario, mode))
    results = matrix.run(source=ENTRY)
    require(sources(args.renderer.resolve()) == pins["inputs"] and reference(args.reference)[1] == baseline,
            "Input changed during replay")
    for result in results.values():
        require(Path(result["entry"]) == ENTRY, "Unexpected test source")
    matrix.report.update(score(cases, results), evidence=pins)
    if args.recheck:
        for field in ("cases", "issues", "nativeIssues"):
            require(old[field] == matrix.report[field], "Stored report disagrees with raw records")
    matrix.finish()
    browser = len(matrix.report["issues"])
    native = len(matrix.report["nativeIssues"])
    print(len(cases), "cases,", browser, "Chrome differences,", native, "native contract failures")
    return int(bool(browser or native))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, OSError, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
