"""Compare tag picker replacement, including native bubbling and live selection, with Chrome."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, reference = map(Path, sys.argv[1:4])
assert not sys.argv[4:]
entry = "examples/tag-picker/src/Replacement.rv"
Path("target/rust").mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(prefix="tag-replacement-", dir="target/rust")).resolve()
print(out, flush=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


same = {"control", "key", "direct", "composing", "changed", "different", "casing", "prefix", "partial", "hold"}
edges = {"cancelled", "closed", "miss", "missSame", "missUp", "erase", "blocked", "closedControl",
         "closedKey", "closedDirect", "closedRepeat", "initialIme", "initialKey", "afterBlur", "afterTag", "spaced"}
space = {"missInsertSpace", "missInsertEnter", "matchInsertSpace", "missKeySpace", "eraseSpace",
         "arrowMissSpace", "arrowMatchSpace", "blockedSpace", "navSpace", "typingSpace", "typingTwoSpaces",
         "cancelledSpace", "closedMissSpace", "closedMatchSpace", "escapeSpace", "changedSpace",
         "eraseNavSpace", "missNavSpace"}
result = {"cli": sha(cli), "source": sha("crates/rufluent/src/RTagPicker.rv"),
          "entry": entry, "entryHash": sha(entry), "cases": {}, "issues": []}
references, jobs = {}, []
actions = None


def command(action):
    if isinstance(action, str):
        return {"key": action}
    kind, = action
    if kind in ("focus", "select"):
        return action
    if kind == "insert":
        return {"type": action[kind]}
    assert kind in ("preedit", "commit", "cancel")
    return {"ime": action}


def validate_reference(case, rows):
    hidden = None
    for index, row in enumerate(rows):
        if not {"dom", "ax"} <= row.keys():
            raise ValueError(f"{case}[{index}] missing DOM/AX data; regenerate with tag_replacement.cjs")
        dom, ax = row["dom"], row["ax"]
        ref, instance = dom["ariaActiveDescendant"], dom["ariaActiveDescendantId"]
        assert (ref is not None) == (row["current"] is not None)
        if ref is None:
            assert instance is None and dom["activeVisible"] is None and dom["activeFocused"] is None
        else:
            assert isinstance(ref, str) and ref and type(instance) is int and instance > 0
            assert dom["activeVisible"] is row["expanded"] and dom["activeFocused"] is False
        assert ax["activeDescendant"] == (ref if dom["activeVisible"] else None)
        assert (dom["controls"] is not None) == row["expanded"]
        assert dom["owns"] == dom["controls"] == ax["controls"]
        # A hidden active option must be the same node when Enter reveals it.
        if hidden is not None:
            assert (ref, instance) == hidden, (case, index, hidden, ref, instance)
        hidden = (ref, instance) if dom["activeVisible"] is False else None
    assert hidden is None, (case, "hidden option never opened")


def dom_reference(combo, case, index):
    required = ("ariaActiveDescendant", "ariaActiveDescendantId")
    missing = [field for field in required if field not in combo]
    if missing:
        raise ValueError(f"{case}[{index}] CLI tree missing {', '.join(missing)}; "
                         "required even when null, cannot infer DOM from AX activeDescendant")
    ref, instance = (combo[field] for field in required)
    if ref is not None and not isinstance(ref, str):
        raise TypeError(f"{case}[{index}] ariaActiveDescendant must be a string or null")
    if instance is not None and type(instance) is not int:
        raise TypeError(f"{case}[{index}] ariaActiveDescendantId must be an integer or null")
    return ref, instance


for theme in ("light", "dark"):
    for scale in (1, 2):
        profile = f"{theme}-{scale}"
        web = json.loads((reference / f"{profile}.json").read_bytes())
        assert web["version"] == "9.75.0" and web["theme"] == theme and web["scale"] == scale
        assert web["cases"].keys() == web["states"].keys()
        if actions is None:
            actions = web["cases"]
            result["mode"] = web["mode"]
            result["browser"] = web["browser"]
            expected = {"--same": same, "--edges": edges, "--all": same | edges, "--space": space}[web["mode"]]
            assert set(actions) == expected and all(actions.values())
        assert web["mode"] == result["mode"] and web["browser"] == result["browser"]
        assert web["cases"] == actions
        for name, edits in actions.items():
            case = f"{profile}-{name}"
            rows = web["states"][name]
            validate_reference(case, rows)
            references[case] = rows
            steps = []
            for action, row in zip(edits, rows, strict=True):
                steps.extend([command(action), {"advanceMs": 32}, {"tree": True}])
            scenario = out / (case + ".json")
            scenario.write_text(json.dumps(steps, indent=2))
            jobs.append(dict(id=case, theme=theme, scale=scale, scenario=str(scenario), motion="reduce"))

matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs, indent=2))
run = subprocess.run([cli, "test", "-p", "rufluent-tag-picker", entry,
                      "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                     capture_output=True)
(out / "matrix.trace.json").write_bytes(run.stdout)
(out / "stderr.log").write_bytes(run.stderr)
data = json.loads(run.stdout)
assert not run.returncode and data["ok"], out
assert [c["id"] for c in data["cases"]] == list(references)


def line(nodes, prefix):
    label, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix + " ")]
    assert label.endswith(".")
    return label


def compare(job, case):
    name = job["id"]
    raw = case["result"]
    assert case["exitCode"] == 0 and raw["ok"] and not raw["requiresVm"] and raw["behavior"] == "rust"
    assert all(s["ok"] for s in raw["steps"])
    assert len(raw["steps"]) == len(json.loads(Path(job["scenario"]).read_bytes()))
    record = result["cases"][name] = {"steps": len(raw["steps"]), "states": []}
    trees = [s["elements"] for s in raw["steps"] if s["action"] == "tree"]
    instances, backends = {}, {}
    for index, (nodes, row) in enumerate(zip(trees, references[name], strict=True)):
        def check(field, actual, expected):
            if actual != expected:
                result["issues"].append([name, index, field, actual, expected])

        combo, = [n for n in nodes if n.get("role") == "EditableComboBox"]
        focused = [n["label"] for n in nodes if n.get("focused")]
        options = [n for n in nodes if n.get("role") == "Option"]
        tags = sorted((n for n in options if n["type"] == "button"), key=lambda n: n["layoutBounds"]["x"])
        popups = [n for n in nodes if n.get("role") == "ListBox" and not n["label"]]
        dom, ax = row["dom"], row["ax"]
        ref, instance = dom_reference(combo, name, index)
        # This fixture gives each option its label as value. Browser and native
        # DOM IDs have different namespaces, independently of numeric node IDs.
        editor = combo["elementId"]
        assert editor.endswith("-editor")
        box = editor.removesuffix("-editor")
        option_id = f"{box}-{row['current']}" if dom["ariaActiveDescendant"] is not None else None
        check("ariaActiveDescendant", ref, option_id)
        backend = dom["ariaActiveDescendantId"]
        check("resolved DOM target", instance is not None, backend is not None)
        if backend is not None and instance is not None:
            check("same active instance", instance, instances.setdefault(backend, instance))
            check("distinct active instances", backend, backends.setdefault(instance, backend))
        visible = [n for n in options if n["type"] != "button" and n["elementId"] == ref and ref is not None]
        check("active visibility", len(visible), int(dom["activeVisible"] is True))
        if visible:
            target = visible[0]
            check("active target id", target["id"], instance)
            check("active label", target["label"], row["current"])
            check("active focus", target["focused"], dom["activeFocused"])
            check("active accessible", target["accessibilityHidden"], False)
        if dom["activeVisible"] is False:
            check("hidden instance exposed", any(n["id"] == instance for n in nodes), False)
        active = combo["activeDescendant"]
        check("AX activeDescendant", active, option_id if ax["activeDescendant"] is not None else None)
        check("AX current", next((n["label"] for n in options if n["elementId"] == active and active is not None), None),
              row["current"] if ax["activeDescendant"] is not None else None)
        check("DOM controls", combo["controls"], box if dom["controls"] is not None else None)
        check("AX controls", combo["controlsList"], [box] if ax["controls"] is not None else [])
        check("owns", [n["ariaOwns"] for n in nodes if n["ariaOwns"] is not None],
              [box] if dom["owns"] is not None else [])
        text = combo["selection"]
        values = dict(value=text["display"], focused=focused[0] if len(focused) == 1 else focused,
                      expanded=combo["expanded"],
                      current=ref.removeprefix(box + "-") if ref is not None else None,
                      history=line(nodes, "History"), selected=[n["label"] for n in tags])
        events = row["events"]
        composing = sum((e[0] == "compositionstart") - (e[0] == "compositionend") for e in events)
        assert composing in (0, 1)
        check("composing", text["composing"], bool(composing))
        if not text["composing"]:
            caret = text["caret"]
            start = caret - len(text["text"])
            assert start >= 0 and text["display"][start:caret] == text["text"]
            values["selection"] = [start, caret]
        else:
            # The native tree retains committed offsets. Read the live preedit range after the frame.
            values["selection"] = list(map(int, line(nodes, "Preedit")[8:-1].split(",")))
        for field, value in values.items():
            check(field, value, row[field])
        check("active reference", active is not None, ax["activeDescendant"] is not None)
        check("listbox", len(popups), int(row["expanded"]))
        check("controls", combo["controls"], popups[0]["elementId"] if popups else None)
        values["input"] = line(nodes, "Inputs")[7:-1]
        check("input", values["input"], "".join(f"({e[3]})" for e in events if e[0] == "input"))
        values.update(ariaActiveDescendant=ref, ariaActiveDescendantId=instance,
                      activeDescendant=active, controls=combo["controls"], controlsList=combo["controlsList"])
        record["states"].append(values)


for job, case in zip(jobs, data["cases"], strict=True):
    compare(job, case)
result["byPath"] = {name: sum(issue[0].split("-", 2)[2] == name for issue in result["issues"])
                    for name in actions}
(out / "report.json").write_text(json.dumps(result, indent=2))
print(len(jobs), "cases", sum(len(r) for r in references.values()), "frames", len(result["issues"]), "issues")
sys.exit(int(bool(result["issues"])))
