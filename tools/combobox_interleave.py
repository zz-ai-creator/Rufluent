"""Compare interleaved ComboBox edits, pointer edges and DOM clicks against offline Chrome."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def command(action, point):
    if isinstance(action, list):
        assert len(action) == 2 and all(isinstance(n, int) for n in action)
        return {"pointerMove": action}, action
    if isinstance(action, str):
        if action == "start":
            return None, point
        if action in ("down", "up"):
            assert point is not None
            return {"pointer" + action.capitalize(): point}, point
        return {"key": action}, point
    kind, = action
    value = action[kind]
    if kind in ("focus", "select", "keyDown", "keyUp"):
        return action, point
    if kind == "click":
        return {"key": {"Open Colors": "Control+j", "Colors": "Control+k"}[value]}, point
    if kind == "insert":
        return {"type": value}, point
    if kind == "preedit" and value == "":
        return {"ime": {"cancel": True}}, point
    # Commit the text with the native editor's own live composition state.
    # Chrome's CDP insertText also dispatches ordinary input if composition already ended.
    assert kind in ("preedit", "commit") and value
    return {"ime": action}, point


def event_fields(row):
    capture = [e for e in row["events"] if e["phase"] == "capture"]
    inputs = [[e["inputType"], e["isComposing"]] for e in capture if e["type"] == "input"]
    clicks = [[e["target"], e["trusted"]] for e in capture
              if e["type"] == "click" and e["target"] in ("Colors", "Open Colors")]
    return inputs, clicks


def plan(reference, out, *, composition=False):
    env = read(reference / "environment.json")
    assert env["version"] == "9.75.0" and env["browser"].startswith("159.")
    assert env["offline"] and env["viewport"] == [480, 520] and env["reducedMotion"] == "reduce"
    assert digest(reference / "disabled.jsx") == env["disabledHash"]
    assert env["locale"] == "en-US" and env["screenshots"] is False
    disabled = (reference / "disabled.jsx").read_bytes()
    marker = b'<Combobox disabled aria-label="Colors"'
    assert disabled.count(marker) == 1
    original = disabled.replace(marker, b'<Combobox aria-label="Colors"')
    assert hashlib.sha256(original).hexdigest() == env["fixtureHash"]
    if "snapshotVersion" in env:
        assert env["snapshotVersion"] == 1
        assert digest(reference / "comboboxes.jsx") == env["fixtureHash"]
        assert digest(reference / "combobox_interleave.cjs") == env["scriptHash"]
    jobs = []
    cases = read(reference / "steps.json")
    # Require the exact action sequences of the explicitly requested suite.
    canonical = json.dumps(cases, sort_keys=True, separators=(",", ":")).encode()
    if composition:
        assert hashlib.sha256(canonical).hexdigest() == "1dc907b7087e8c27b8750c67fd533387202973b6a232ee3a3fd3c4d6ccc645be"
        assert len(cases) == 10 and sum(map(len, cases.values())) == 71
        entries = {"regular": "Interleave.rv"}
    else:
        assert hashlib.sha256(canonical).hexdigest() == "d4f2b9a312ffbf42d33ddcc28ce8e1de5f626cc38ddb6fff73800bcf59fac63c"
        assert len(cases) == 33 and sum(map(len, cases.values())) == 280
        entries = {"regular": "Interleave.rv", "disabled": "InterleaveDisabled.rv"}
    groups = {g: [] for g in entries}
    refs = {}
    manifest = {"reference": reference.name, "browser": env["browser"], "fluent": env["version"],
                "hashes": {}, "entries": {}, "profiles": {}, "steps": 0, "states": 0}
    for group, entry in entries.items():
        source = Path("examples/comboboxes/src") / entry
        manifest["entries"][group] = {"file": source.as_posix(), "sha256": digest(source)}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            profile = f"{theme}-{scale}"
            path = reference / f"{profile}.json"
            doc = read(path)
            assert doc["browser"] == env["browser"] and doc["version"] == env["version"]
            assert doc["theme"] == theme and doc["scale"] == scale
            assert doc["cases"] == cases and doc["states"].keys() == cases.keys()
            manifest["hashes"][path.name] = digest(path)
            counts = Counter()
            for name, actions in cases.items():
                rows = doc["states"][name]
                job = f"{profile}-{name}"
                point, pressed = None, False
                commands, mapped = [], []
                disabled = name.startswith("disabled-")
                for index, (action, row) in enumerate(zip(actions, rows, strict=True)):
                    assert action == row["action"] and row["inputDisabled"] is disabled
                    assert row["trigger"]["aria-expanded"] == row["arrow"]["aria-expanded"] == str(row["expanded"]).lower()
                    assert row["trigger"].get("aria-activedescendant") == row["activeId"]
                    targets = [n["text"] for n in row["rawOptions"] if n["id"] == row["activeId"]]
                    assert targets == ([] if row["activeId"] is None else [row["current"]])
                    assert (row["activeId"] is None) == (row["current"] is None)
                    assert row["exposed"] == (row["options"] if row["expanded"] else [])
                    assert row["visible"] == [label for label, _ in row["exposed"]]
                    assert row["value"].isascii() and 0 <= row["selection"][0] <= row["selection"][1] <= len(row["value"])
                    inputs, clicks = event_fields(row)
                    if action in ("down", "up"):
                        assert pressed is (action == "up")
                        pressed = not pressed
                    if isinstance(action, dict) and "commit" in action:
                        counts["commit " + str(inputs)] += 1
                    if isinstance(action, dict) and "click" in action:
                        assert clicks == [[action["click"], False]]
                    if not row["expanded"] and row["activeId"]:
                        counts["closed with current"] += 1
                    cmd, point = command(action, point)
                    mapped.append(cmd)
                    if cmd is not None:
                        commands.append(cmd)
                    else:
                        assert action == "start" and index == 0
                    commands.extend([{"advanceMs": 32}, {"tree": True}])
                assert not pressed
                scenario = out / (job + ".json")
                write(scenario, commands)
                group = "disabled" if disabled else "regular"
                groups[group].append(dict(id=job, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))
                refs[job] = rows, mapped, len(commands)
                jobs.append(dict(id=job, entry="disabled.jsx" if disabled else "comboboxes.jsx",
                                 profile=path.name, actions=actions, states=len(rows)))
                manifest["steps"] += len(commands)
                manifest["states"] += len(rows)
            manifest["profiles"][profile] = dict(counts)
    if "snapshotVersion" in env:
        sources = ["environment.json", "steps.json", "combobox_interleave.cjs", "stable.cjs",
                   "comboboxes.jsx", "disabled.jsx", *manifest["hashes"]]
        assert read(reference / "jobs.json") == dict(
            version=1, jobs=jobs, sha256={name: digest(reference / name) for name in sources}
        ), "Chrome job snapshot does not match the input files"
    for group, jobs in groups.items():
        write(out / (group + ".json"), jobs)
        manifest["entries"][group]["jobs"] = len(jobs)
    assert (len(refs), manifest["states"]) == ((40, 284) if composition else (132, 1120))
    write(out / "plan.json", manifest)
    return manifest, groups, refs


def capture(folder, reference, groups, cli_hash):
    paths = ["plan.json"]
    for group, jobs in groups.items():
        paths.extend([group + ".json", group + ".trace.json"])
        paths.extend(job["id"] + ".json" for job in jobs)
    sources = ["environment.json", "steps.json", "disabled.jsx"]
    if "snapshotVersion" in read(reference / "environment.json"):
        sources.append("jobs.json")
    return dict(version=1, cli=cli_hash, files={p: digest(folder / p) for p in paths},
                reference={p: digest(reference / p) for p in sources})


def verify_trace(folder, reference, out, manifest, groups, refs):
    # Use only generated local file names. Never follow scenario paths from a foreign matrix.
    assert read(folder / "plan.json") == manifest, "plan or reference changed"
    previous = read(folder / "report.json")
    assert previous["reference"] == reference.name
    assert list(previous["cases"]) == [job["id"] for jobs in groups.values() for job in jobs]
    assert previous["measured"] == manifest["states"] and not previous["failures"]
    for group, jobs in groups.items():
        saved = read(folder / (group + ".json"))
        for old, job in zip(saved, jobs, strict=True):
            name = job["id"]
            original = PurePosixPath(old["scenario"].replace(chr(92), "/"))
            assert original.parts[-2:] == (folder.name, name + ".json"), name
            assert {**old, "scenario": job["scenario"]} == job, name
            assert read(folder / original.name) == read(out / original.name), name
            rows, mapped, steps = refs[name]
            stored = previous["cases"][name]
            assert stored["steps"] == steps, name
            for row, cmd, record in zip(rows, mapped, stored["states"], strict=True):
                assert record["action"] == row["action"] and record["command"] == cmd, name
    snapshot = capture(folder, reference, groups, previous["cli"])
    if "captureHash" in previous or (folder / "capture.json").exists():
        assert previous["captureHash"] == digest(folder / "capture.json")
        assert read(folder / "capture.json") == snapshot, "changed input or raw trace"
        status = "matched"
    else:
        # Older reports did not hash the trace bytes or the executed commands at capture time.
        status = "legacy-unsealed"
    write(out / "replayed-inputs.json", snapshot)
    return previous["cli"], status


def verify_steps(job, raw, entry, out):
    assert raw["backend"] == "ruvis" and raw["engine"] == "native"
    assert raw["entry"].replace(chr(92), "/") == entry, job["id"]
    commands = read(out / (job["id"] + ".json"))
    for step, cmd in zip(raw["steps"], commands, strict=True):
        assert [step["action"]] == list(cmd), job["id"]
        if step["action"] == "tree":
            assert (step["width"], step["height"], step["scale"]) == (480, 520, job["scale"])


def line(nodes, prefix):
    value, = [n["text"] for n in nodes if (n.get("text") or "").startswith(prefix + " ")]
    assert value.endswith(".")
    return value[len(prefix) + 1:-1]


def new_events(nodes, field, previous):
    sequence = line(nodes, field)
    assert sequence.startswith(previous)
    suffix = sequence[len(previous):]
    events = []
    for event in suffix.split("|"):
        if event:
            name, flag = event.rsplit(":", 1)
            assert flag in ("true", "false")
            events.append([name, flag == "true"])
    return sequence, events


def final_current(combo, nodes, witnesses, index, row, early):
    # The raw attribute and resolved instance are independent from visible AX relations.
    # A collapsed option can be absent from the drawn nodes. Only reuse a witnessed
    # (id, elementId) pair from the same job. These fixtures have static option names.
    for node in nodes:
        if node["role"] == "Option":
            witnesses[node["id"]] = (node["elementId"], node["label"], index)
        else:
            witnesses.pop(node["id"], None)
    state = dict(expanded=combo["expanded"], webExpanded=row["expanded"],
                 expected=row["current"], early=early, webAttribute=row["activeId"])
    if "ariaActiveDescendant" not in combo or "ariaActiveDescendantId" not in combo:
        return dict(state, status="unobservable")
    attr, instance = combo["ariaActiveDescendant"], combo["ariaActiveDescendantId"]
    state.update(attribute=attr, instance=instance)
    current = None
    if attr is not None or instance is not None:
        target = witnesses.get(instance)
        if not attr or type(instance) is not int or not target or target[0] != attr or not target[1]:
            return dict(state, status="unresolved")
        _, current, state["witnessFrame"] = target
    return dict(state, status="observed", current=current, match=current == row["current"])


def summarize(result):
    clicks = {"isTrustedOnly": [], "missingClick": [], "other": []}
    for job, index, field, actual, expected in result["issues"]:
        if field != "clicks":
            continue
        if not actual and expected:
            kind = "missingClick"
        elif [a[0] for a in actual] == [e[0] for e in expected]:
            kind = "isTrustedOnly"
        else:
            kind = "other"
        clicks[kind].append([job, index, actual, expected])
    result["clickDifferences"] = dict(counts={key: len(rows) for key, rows in clicks.items()}, cases=clicks)
    dom = result["finalDom"]
    counts = dict(open=Counter(), closed=Counter())
    issues = []
    for job, states in dom["cases"].items():
        for index, state in enumerate(states):
            counter = counts["open" if state["expanded"] else "closed"]
            counter[state["status"]] += 1
            if state["status"] == "unobservable":
                continue
            if state.get("witnessFrame", index) < index:
                counter["priorWitness"] += 1
            if not state.get("match"):
                issues.append([job, index, state])
                counter["mismatches"] += 1
            elif state["early"] != state["expected"]:
                counter["earlyOnly"] += 1
    total = counts["open"] + counts["closed"]
    missing = total["unobservable"]
    status = "observed" if not missing else ("partial" if total["observed"] else "unobservable")
    dom.update(status=status, byState=counts, measured=total["observed"], unavailable=missing,
               unresolved=total["unresolved"], earlyOnly=total["earlyOnly"] if total["observed"] else None,
               mismatches=len(issues) if status != "unobservable" else None, issues=issues)


def compare(job, raw, ref, result):
    rows, mapped, expected_steps = ref
    assert raw["ok"] and not raw["requiresVm"] and raw["behavior"] == "rust"
    assert len(raw["steps"]) == expected_steps and all(s["ok"] for s in raw["steps"])
    trees = [s["elements"] for s in raw["steps"] if s["action"] == "tree"]
    witnesses = {}
    final = result["finalDom"]["cases"][job] = []
    inputs, clicks = "", ""
    record = result["cases"][job] = {"steps": expected_steps, "states": []}
    for index, (nodes, row, cmd) in enumerate(zip(trees, rows, mapped, strict=True)):
        combo, = [n for n in nodes if n["role"] == "EditableComboBox"]
        arrow, = [n for n in nodes if n["role"] == "Button" and n["label"] == "Open Colors"]
        options = sorted((n for n in nodes if n["role"] == "Option"), key=lambda n: n["layoutBounds"]["y"])
        boxes = [n for n in nodes if n["role"] == "ListBox"]
        selection = combo["selection"]
        if selection["composing"]:
            # The tree describes the committed selection. Get the live DOM range after the frame.
            offsets = line(nodes, "Preedit")
            actual_range = [int(n) for n in offsets.split(",")] if offsets not in ("", "?") else None
        else:
            caret = selection["caret"]
            start = caret - len(selection["text"])
            assert start >= 0 and selection["display"][start:caret] == selection["text"]
            actual_range = [start, caret]
        inputs, input_delta = new_events(nodes, "Inputs", inputs)
        clicks, click_delta = new_events(nodes, "Clicks", clicks)
        input_web, click_web = event_fields(row)
        active = combo["activeDescendant"]
        # A collapsed list can have a real DOM active option but no exposed option.
        dom_active = line(nodes, "Current")
        current = dom_active or None
        final.append(final_current(combo, nodes, witnesses, index, row, current))
        focused = [n["label"] for n in nodes if n["focused"]]
        actual = dict(active=focused, value=selection["display"], selection=actual_range,
                      history="History " + line(nodes, "History") + ".", current=current,
                      expanded=[combo["expanded"], arrow["expanded"]],
                      disabled=[combo["disabled"], arrow["disabled"]],
                      domOptions=line(nodes, "Options"),
                      exposed=[[n["label"], n["selected"]] for n in options],
                      listboxes=len(boxes), inputs=input_delta, clicks=click_delta)
        expected = dict(active=[] if row["active"] is None else [row["active"]],
                        value=row["value"], selection=row["selection"], history=row["history"],
                        current=row["current"], expanded=[row["expanded"]] * 2,
                        disabled=[row["inputDisabled"], row["arrow"].get("aria-disabled") == "true"],
                        domOptions=",".join(f"{n}={str(s).lower()}" for n, s in row["options"]),
                        exposed=row["exposed"], listboxes=int(row["expanded"]), inputs=input_web, clicks=click_web)
        if row["expanded"]:
            actual["visibleCurrent"] = next((n["label"] for n in options if n["elementId"] == active), None)
            expected["visibleCurrent"] = row["current"]
        frame = dict(action=row["action"], command=cmd, expected=expected, actual=actual,
                     nativeComposing=selection["composing"], nativeActiveId=active,
                     webActiveId=row["activeId"], nativeControls=combo["controls"])
        record["states"].append(frame)
        for field, value in actual.items():
            if value != expected[field]:
                result["issues"].append([job, index, field, value, expected[field]])
        controls = boxes[0]["elementId"] if boxes else None
        if combo["controls"] != controls:
            result["issues"].append([job, index, "controls target", combo["controls"], controls])


def stable_control(original, stable, out, manifest, groups, composition):
    """Compare the sealed native actions to a second React recording without recapturing."""
    base = read(original / "environment.json")
    other = read(stable / "environment.json")
    assert not base.get("stableChildren") and other["stableChildren"] is True
    assert base["fixtureHash"] == other["sourceHash"]
    source = (original / "comboboxes.jsx").read_text(encoding="utf8")
    first = source.index("<Option ")
    end = source.index("</Combobox>", first)
    options = [line.strip() for line in source[first:end].strip().splitlines()]
    assert len(options) == 4
    declaration = "const options=(<>\n  " + "\n  ".join(options) + "\n</>).props.children\n"
    expected = source[:first] + "{options}\n      " + source[end:]
    expected = expected.replace("function Page(){", declaration + "function Page(){", 1)
    assert (stable / "comboboxes.jsx").read_text(encoding="utf8") == expected
    for key in ("browser", "version", "react", "combobox", "locale", "viewport", "reducedMotion"):
        assert base[key] == other[key], key
    assert read(original / "steps.json") == read(stable / "steps.json")
    control = out / "stable"
    control.mkdir()
    check, new_groups, refs = plan(stable, control, composition=composition)
    for key in ("entries", "states", "steps"):
        assert manifest[key] == check[key], key
    assert list(groups) == list(new_groups)
    for group, jobs in groups.items():
        for job, new in zip(jobs, new_groups[group], strict=True):
            assert {**job, "scenario": new["scenario"]} == new
            assert read(Path(job["scenario"])) == read(Path(new["scenario"])), job["id"]
    return refs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--composition", action="store_true", help="Use the ten composition and focus paths")
    parser.add_argument("--stable-reference", type=Path,
                        help="Also score the verified trace against a stable-children recording")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan-only", action="store_true", help="Validate Chrome data and write action matrices only")
    mode.add_argument("--trace", type=Path, help="Compare an existing output directory without starting the CLI")
    parser.add_argument("paths", nargs="+", type=Path, metavar="PATH", help="[CLI RUVIS] REFERENCE")
    args = parser.parse_args()
    if args.stable_reference and not args.trace:
        parser.error("--stable-reference requires --trace and the original reference")
    replay = args.plan_only or args.trace is not None
    if len(args.paths) != (1 if replay else 3):
        parser.error("Expected REFERENCE only for --plan-only or --trace DIR, otherwise CLI RUVIS REFERENCE")
    root = Path("target/rust")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="combo-interleave-", dir=root)).resolve()
    print(out, flush=True)
    manifest, groups, refs = plan(args.paths[-1], out, composition=args.composition)
    print(len(refs), "paths", manifest["states"], "states", manifest["steps"], "steps", flush=True)
    if args.plan_only:
        return 0
    if args.trace:
        cli_hash, status = verify_trace(args.trace, args.paths[-1], out, manifest, groups, refs)
    else:
        cli, renderer = (p.resolve() for p in args.paths[:2])
        cli_hash = digest(cli)
    result = {"cli": cli_hash, "reference": manifest["reference"], "cases": {}, "issues": [], "failures": []}
    result["finalDom"] = {"cases": {}}
    result["runnerHash"] = digest(Path(__file__))
    if args.trace:
        result["captureStatus"] = status
        result["trace"] = str(args.trace.resolve())
    control = None
    if args.stable_reference:
        assert status == "matched", "Stable comparison needs a sealed trace"
        alternate = stable_control(args.paths[-1], args.stable_reference, out, manifest, groups, args.composition)
        control = dict(reference=args.stable_reference.name, cases={}, issues=[], finalDom={"cases": {}})
    for group, jobs in groups.items():
        trace = group + ".trace.json"
        if args.trace:
            data = read(args.trace / trace)
        else:
            proc = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", manifest["entries"][group]["file"],
                                   "--engine", "native", "--ruvis-path", renderer,
                                   "--matrix", out / (group + ".json"), "--json"], capture_output=True)
            (out / trace).write_bytes(proc.stdout)
            (out / (group + ".stderr.log")).write_bytes(proc.stderr)
            data = json.loads(proc.stdout)
            if proc.returncode or not data.get("ok"):
                result["failures"].append([group, "runner", proc.returncode, data.get("diagnostics")])
        if not data.get("cases"):
            result["failures"].append([group, "missing cases", data.get("diagnostics")])
            continue
        assert [case["id"] for case in data["cases"]] == [job["id"] for job in jobs]
        assert data["ok"] and data["schemaVersion"] == 1
        for case, job in zip(data["cases"], jobs, strict=True):
            name = case["id"]
            raw = case["result"]
            if case["exitCode"] or not raw["ok"]:
                result["failures"].append([name, "runner", case["exitCode"], raw.get("diagnostics")])
                continue
            try:
                verify_steps(job, raw, manifest["entries"][group]["file"], out)
                compare(name, raw, refs[name], result)
                if control is not None:
                    compare(name, raw, alternate[name], control)
            except (AssertionError, KeyError, TypeError, ValueError) as error:
                result["failures"].append([name, "unreadable state", repr(error)])
    result["byField"] = dict(Counter(i[2] for i in result["issues"]))
    result["byPath"] = {name: sum(i[0].split("-", 2)[2] == name for i in result["issues"])
                        for name in read(args.paths[-1] / "steps.json")}
    result["measured"] = sum(len(case["states"]) for case in result["cases"].values())
    if not args.trace:
        write(out / "capture.json", capture(out, args.paths[-1], groups, cli_hash))
        result["captureHash"] = digest(out / "capture.json")
    control_failed = False
    if control is not None:
        assert not result["failures"] and list(control["cases"]) == list(result["cases"])
        control["byField"] = dict(Counter(i[2] for i in control["issues"]))
        control["measured"] = sum(len(c["states"]) for c in control["cases"].values())
        assert control["measured"] == manifest["states"]
        summarize(control)
        control["cli"] = cli_hash
        control["trace"] = result["trace"]
        control["captureStatus"] = status
        control["runnerHash"] = result["runnerHash"]
        control_failed = bool(control["issues"] or control["finalDom"]["issues"] or control["finalDom"]["unavailable"])
        write(out / "stable" / "report.json", control)
        print("stable children", control["byField"], "final DOM", control["finalDom"]["mismatches"])
    summarize(result)
    dom = result["finalDom"]
    write(out / "report.json", result)
    print("clicks", result["clickDifferences"]["counts"])
    print("final DOM", dom["status"], dom["mismatches"], "mismatches", dom["unavailable"], "unavailable",
          dom["earlyOnly"], "early only")
    print(result["measured"], "states read", len(result["failures"]), "failures",
          len(result["issues"]), "issues", result["byField"])
    return int(bool(control_failed or result["issues"] or result["failures"] or result["measured"] != manifest["states"]
                    or dom["issues"] or dom["unavailable"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(main())
