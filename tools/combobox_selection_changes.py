"""Check single-select Combobox edits, blur and changes to the option collection.

Run from the repository root after preparing the library and example.

    node tools/reference/combobox_selection_changes.cjs
    python -B tools/combobox_selection_changes.py CLI RUVIS_CRATE WEB_DIR [--recheck NATIVE_DIR]

The light 1x comparison covers settled keyboard and inserted-text behavior. It
checks callback payloads and order. Event trust, timing and pixels are outside this comparison.
"""
import json
from pathlib import Path
import sys

from combobox_batch import sources
from visual_matrix import VisualMatrix, digest


ENTRY = Path("examples/comboboxes/tests/SelectionChanges.rv")
COLLECTOR = Path(__file__).resolve().parent / "reference/combobox_selection_changes.cjs"
KINDS = dict(bare=1, initial=2, seed=3, both=4, managed=5, free=6, fixed=7)
OPTIONS = dict(Amber="A", Blue="B", Berry="B", Coral="C", Denim="D")

# Independently specify the required coverage. A partial or duplicated web
# scenario must not change the native actions or silently reduce coverage.
SUITES = {
    "evidence": {
        "bare": ["b Escape", "x 2 1 Escape", "#Blue Tab Enter Escape", "#Bl Tab Enter Escape", "#Denim Shift+Tab Tab"],
        "initial": ["ArrowDown Escape", "d Escape", "d 1 Escape", "d 2 Escape",
                    "d 3 Escape ArrowDown", "d 4 Escape ArrowDown", "#De 3 Tab", "#De 4 Tab", "#De ArrowDown Enter"],
        "managed": ["d Escape", "d 1 Escape", "d 3 Escape ArrowDown", "d 4 Escape ArrowDown",
                    "#De Tab", "#Denim Tab", "d 4 Enter", "x Escape"],
        "seed": ["ArrowDown Escape", "Control+a d Escape", "Control+a #De Tab"],
        "both": ["Control+a d Escape", "Control+a #De Tab", "Control+a d 4 Escape"],
        "fixed": ["Control+a #B Tab", "Control+a #De Tab"],
        "free": ["d Escape Tab Tab", "#Blue Tab Tab"],
    },
    "idle": {
        "initial": ["3 ArrowDown Escape", "4 ArrowDown Escape", "ArrowDown 4 Escape", "d 4 Escape 3 ArrowDown Escape"],
        "managed": ["3 ArrowDown Escape", "4 ArrowDown Escape", "ArrowDown 4 Escape", "d 4 Escape 3 ArrowDown Escape"],
        "both": ["4 ArrowDown Escape", "ArrowDown 4 Escape"],
        "bare": ["ArrowDown ArrowDown Enter 4 ArrowDown Escape", "ArrowDown ArrowDown Enter 3 ArrowDown Escape"],
    },
}


def callbacks(calls):
    out = ""
    for kind, *args in calls:
        if kind == "input":
            value, = args
            out += f"({value})"
        elif kind == "pick":
            event, value, proposed = args
            assert event in ("keydown", "blur", "change")
            assert proposed == ([] if value is None else [value])
            out += f"{value or ''}[{''.join(proposed)}]"
        else:
            assert kind in ("open", "close") and args == ["keydown"]
            out += "+" if kind == "open" else "-"
    return out


def reference(folder):
    path = folder / "reference.json"
    data = json.loads(path.read_bytes())
    assert data["profile"] == "light-1" and data["browser"].startswith("159.")
    assert data["react"] == data["reactDom"] == "19.3.1"
    assert data["fluent"] == "9.75.0" and data["combobox"] == "9.17.10"
    assert not data["errors"] and not data["requests"]
    assert data["probe"] == digest(COLLECTOR)
    assert data["stable"] == digest(COLLECTOR.with_name("stable.cjs"))
    assert data["lock"] == digest(COLLECTOR.with_name("package-lock.json"))
    cases = data.pop("cases")
    plans = {}
    for group, suite in SUITES.items():
        index = 0
        for name, sequences in suite.items():
            for sequence in sequences:
                key = f"{group}-{index:02d}-{name}"
                index += 1
                case = cases[key]
                assert case["name"] == name, key
                pause = [{"advanceMs": 32}, {"tree": True}]
                steps = [{"focus": "Before"}, {"key": str(KINDS[name])}, *pause]
                for action, web in zip(["Tab", *sequence.split()], case["states"], strict=True):
                    assert web["action"] == action and web["same"] is True, key
                    assert type(web["unresolved"]) is bool
                    if web["unresolved"]:
                        assert web["active"] is None and web["options"] is None, key
                    a, b = web["range"]
                    assert 0 <= a <= b <= len(web["value"]), key
                    callbacks(web["calls"])
                    cmd = {"type": action[1:]} if action.startswith("#") else {"key": action}
                    steps.extend([cmd, *pause])
                plans[key] = steps
    assert list(cases) == list(plans) and len(plans) == 44
    return dict(data, sha256=digest(path)), cases, plans


def text(nodes, prefix):
    line, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix)]
    assert line.endswith(".")
    return line[len(prefix):-1]


def editor(nodes):
    combo, = [n for n in nodes if n["role"] == "EditableComboBox" and n["label"] == "Colors"]
    assert combo["elementId"].startswith("input-combobox-")
    return combo


def focus(nodes):
    return [n["label"] for n in nodes if n["focused"]]


def compare(report, key, case, result, steps):
    assert result["ok"] and result["backend"] == "ruvis"
    assert result["behavior"] == "rust" and not result["requiresVm"] and result["engine"] == "native"
    assert all(s["ok"] for s in result["steps"])
    assert [s["action"] for s in result["steps"]] == [next(iter(a)) for a in steps]
    frames = [s for s in result["steps"] if s["action"] == "tree"]
    assert all((s["width"], s["height"], s["scale"]) == (480, 350, 1) for s in frames)
    first, *trees = [s["elements"] for s in frames]
    kind = KINDS[case["name"]]
    record = report["cases"][key] = dict(owner=case["name"], steps=len(steps), states=[])
    assert focus(first) == ["Before"] and not text(first, "Calls|")
    assert text(first, "Status|") == f"{kind}|0|0|0"
    original = editor(first)
    box = original["elementId"].removeprefix("input-")
    previous, mode = "", "0"
    for i, (web, nodes) in enumerate(zip(case["states"], trees, strict=True)):
        # The detached list can leave a stale Chrome ID. Check the resolved
        # target and require native to clear the relation in this case.
        if web["unresolved"]:
            report["unresolvedWebIds"].append([key, i, web["action"]])
        if web["action"] in ("3", "4"):
            mode = web["action"]
        combo = editor(nodes)
        arrow, = [n for n in nodes if n["role"] == "Button" and n["label"] == "Open Colors"]
        selection = combo["selection"]
        caret = selection["caret"]
        rows = sorted((n for n in nodes if n["role"] in ("Option", "MenuItemCheckbox")),
                      key=lambda n: n["layoutBounds"]["y"])
        popups = [n for n in nodes if n["role"] in ("ListBox", "Menu")]
        current = text(nodes, "Calls|")
        assert current.startswith(previous)
        delta, previous = current[len(previous):], current
        ref = box + "-" + OPTIONS[web["active"]] if web["active"] else None
        inst = combo["ariaActiveDescendantId"]
        actual = dict(
            status=text(nodes, "Status|"), same=all(combo[k] == original[k] for k in ("id", "elementId")),
            focused=focus(nodes), editor=combo["focused"], arrow=arrow["focused"],
            value=combo["value"], display=selection["display"], composing=selection["composing"],
            selection=[caret - len(selection["text"]), caret], selectedText=selection["text"],
            expanded=[combo["expanded"], arrow["expanded"]], controls=combo["controls"],
            controlsList=combo["controlsList"], popup=[[n["role"], n["elementId"]] for n in popups],
            rows=[[n["role"], n["elementId"], n["label"], n["disabled"], n["selected"]] for n in rows],
            dom=combo["ariaActiveDescendant"], resolved=inst is not None,
            visibleTarget=[n["elementId"] for n in rows if n["id"] == inst],
            accessible=combo["activeDescendant"], calls=delta,
        )
        expanded = web["options"] is not None
        assert expanded == (web["checked"] is not None)
        got_focus = {"after": "After", "before": "Before"}.get(web["focused"], web["focused"])
        a, b = web["range"]
        expected = dict(
            status=f"{kind}|{web['rev']}|{web['other']}|{mode}", same=True, focused=[got_focus],
            editor=got_focus == "Colors", arrow=got_focus == "Open Colors",
            value=web["value"], display=web["value"], composing=False,
            selection=[a, b], selectedText=web["value"][a:b], expanded=[expanded, expanded],
            controls=box if expanded else None, controlsList=[box] if expanded else [],
            popup=[["ListBox", box]] if expanded else [],
            rows=[["Option", box + "-" + OPTIONS[label], label, label == "Coral", label in web["checked"]]
                  for label in web["options"] or []],
            dom=ref, resolved=ref is not None, visibleTarget=[ref] if expanded and ref else [],
            accessible=ref if expanded else None, calls=callbacks(web["calls"]),
        )
        record["states"].append(dict(action=web["action"], actual=actual, expected=expected,
                                     instance=inst, chromeCalls=web["calls"]))
        for field, got in actual.items():
            if type(got) is not type(expected[field]) or got != expected[field]:
                report["issues"].append([key, i, field, got, expected[field]])
        for n in rows:
            if type(n["selected"]) is not bool:
                report["issues"].append([key, i, "non-boolean selection", n["elementId"]])


def score(cases, plans, results, entry):
    assert list(results) == list(cases)
    hosts = {result["executable"] for result in results.values()}
    assert len(hosts) == 1
    report = dict(host=hosts.pop(), cases={}, issues=[], unresolvedWebIds=[])
    for key, case in cases.items():
        assert Path(results[key]["entry"]) == entry, key
        compare(report, key, case, results[key], plans[key])
    report["states"] = sum(len(c["states"]) for c in report["cases"].values())
    report["steps"] = sum(map(len, plans.values()))
    report["failedCases"] = sorted({issue[0] for issue in report["issues"]})
    assert report["states"] == 189 and report["steps"] == 743
    return report


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    matrix = VisualMatrix("comboboxes", prefix="combo-selection")
    args = matrix.args
    web, cases, plans = reference(args.reference)
    renderer = args.renderer.resolve()
    pins = dict(reference=web, inputs=sources(renderer), fixture=digest(ENTRY))
    if args.recheck:
        old = json.loads((matrix.root / "report.json").read_bytes())
        assert old["cli"] == matrix.report["cli"] and old["evidence"] == pins, "Changed inputs"
    for key, actions in plans.items():
        matrix.add(key, "light", 1, actions, "reduce")
    results = matrix.run(source=ENTRY)
    assert sources(renderer) == pins["inputs"] and digest(ENTRY) == pins["fixture"]
    assert reference(args.reference)[0] == web
    scored = score(cases, plans, results, ENTRY)
    if args.recheck:
        for key, value in scored.items():
            assert old[key] == value, f"Stored {key} differs from raw records"
    matrix.report.update(scored, evidence=pins)
    matrix.finish()
    print(len(cases), "cases,", scored["states"], "states,", scored["steps"], "steps,",
          len(scored["issues"]), "differences,", len(scored["unresolvedWebIds"]), "unresolved Chrome IDs")
    return int(bool(scored["issues"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, OSError, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
        print("Invalid selection evidence", repr(error), file=sys.stderr)
        sys.exit(2)
