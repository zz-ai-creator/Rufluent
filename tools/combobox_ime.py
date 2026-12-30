"""Compare editable combobox state and input history during injected composition."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")


def plan(reference: Path, root: Path, *, replace=False, detail=False, edges=False):
    """Write the four scripts and the matrix, then return jobs and browser expectations."""
    if edges and replace:
        raise ValueError("--key-edges only applies to the four-key probe")
    jobs, expected = [], {}
    keys = (["caretCommit", "caretCancel", "rangeCommit", "rangeCancel"] if replace
            else ["ArrowRight", "ArrowDown", "Enter", "Escape"])
    for key in keys:
        scenario = root / f"{key}.json"
        # CDP can inject both edges without the desktop IME's default Escape action.
        key_actions = [{"key": key}]
        if edges:
            key_actions = [{"keyEdge": {"key": key, "pressed": pressed}} for pressed in (True, False)]
        steps = [
            {"focus": "Colors"}, {"tree": True},
            {"ime": {"preedit": "ni"}}, {"tree": True},
            *key_actions, {"tree": True},
            {"ime": {"commit": "\u4f60"}}, {"tree": True},
        ]
        if replace:
            steps = [
                {"focus": "Colors"}, {"key": "B"}, {"key": "l"},
                {"key": "Shift+ArrowLeft" if key.startswith("range") else "ArrowLeft"}, {"tree": True},
                {"ime": {"preedit": "n"}}, {"tree": True},
                {"ime": {"preedit": "ni"}}, {"tree": True},
                {"ime": {"cancel": True} if key.endswith("Cancel") else {"commit": "\u4f60"}}, {"tree": True},
            ]
        scenario.write_text(json.dumps(steps))
    for theme in ("light", "dark"):
        for scale in (1, 2):
            prefix = f"{theme}-{scale}"
            web = json.loads((reference / f"{prefix}.json").read_bytes())
            assert web["version"] == "9.75.0" and list(web["cases"]) == keys
            for key in keys:
                name = f"{prefix}-{key}"
                expected[name] = web["cases"][key]
                jobs.append(dict(id=name, theme=theme, scale=scale, scenario=str(root / f"{key}.json")))
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    return jobs, expected


def score(jobs, expected, data, cli_hash, *, replace=False, detail=False, edges=False):
    """Compare one fixture's matrix with its browser observations."""
    if edges and replace:
        raise ValueError("--key-edges only applies to the four-key probe")
    step_count = 11 if replace else 8 + int(edges)
    report = {"cli": cli_hash, "cases": {}, "issues": []}
    if edges:
        report.update(syntheticKeyEdges=True, platformDefaults=False, keyboardEventsCompared=False)
        if detail:
            report.update(browserKeyRowsOnly={}, eventFieldDiffs=[])
            fields_by_index = ("type", "inputType", "data", "isComposing", "cancelable", "value", "start", "end")
    for job, case in zip(jobs, data["cases"], strict=True):
        name = job["id"]
        result = case["result"]
        assert case["id"] == name and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == step_count and all(s["ok"] for s in result["steps"])
        if edges:
            actions = json.loads(Path(job["scenario"]).read_bytes())
            assert [s["action"] for s in result["steps"]] == [next(iter(a)) for a in actions]
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        assert len(trees) == 4
        rows = report["cases"][name] = []
        if detail:
            # The fixture uses no literal tilde, colon or bar in its input data.
            # Tilde distinguishes null from an empty string in every column.
            reference_events = []
            key_rows = []
            for row in expected[name]:
                assert len(row) == 9
                if row[0] in ("keydown", "keyup"):
                    key_rows.append(row)
                    continue
                assert row[0] in ("compositionstart", "compositionupdate", "compositionend", "beforeinput", "input")
                assert row[-1] is None
                reference_events.append(row[:8])
            if edges:
                key = Path(job["scenario"]).stem
                assert [(r[0], r[-1]) for r in key_rows] == [("keydown", key), ("keyup", key)]
                report["browserKeyRowsOnly"][name] = key_rows
            assert reference_events and reference_events[-1][0] in ("input", "compositionend")
            text, = [n["text"] for n in trees[-1] if (n.get("text") or "").startswith("Trace ")]
            assert text.endswith(".")
            for item in text[6:-1].split("|"):
                if not item:
                    continue
                fields = [None if v == "~" else v for v in item.split(":")]
                assert len(fields) == 8
                for i in (3, 4):
                    fields[i] = {None: None, "true": True, "false": False}[fields[i]]
                for i in (6, 7):
                    if fields[i] is not None:
                        fields[i] = int(fields[i])
                rows.append(fields)
            if rows != reference_events:
                report["issues"].append([name, "editing events", rows, reference_events])
                if edges:
                    for i in range(max(len(rows), len(reference_events))):
                        if i >= min(len(rows), len(reference_events)):
                            report["eventFieldDiffs"].append([name, i, "row", rows[i:i+1], reference_events[i:i+1]])
                            continue
                        for field, actual, wanted in zip(fields_by_index, rows[i], reference_events[i], strict=True):
                            if actual != wanted:
                                report["eventFieldDiffs"].append([name, i, field, actual, wanted])
            continue
        for stage, (tree, ref) in enumerate(zip(trees, expected[name], strict=True)):
            editor, = [n for n in tree if n.get("label") == "Colors" and n.get("selection")]
            log, = [n["text"] for n in tree if (n.get("text") or "").startswith("History ")]
            row = dict(display=editor["selection"]["display"], expanded=editor["expanded"],
                       history=log, focused=editor["focused"])
            assert row.keys() == ref.keys()
            rows.append(row)
            for field, value in ref.items():
                if row[field] != value:
                    report["issues"].append([name, stage, field, row[field], value])
    return report


def main():
    cli, renderer, reference = map(Path, sys.argv[1:4])
    flags = sys.argv[4:]
    replace = "--replace" in flags
    detail = "--detail" in flags
    edges = "--key-edges" in flags
    assert len(flags) == int(replace) + int(detail) + int(edges)
    if edges and replace:
        raise SystemExit("--key-edges only applies to the four-key probe")
    root = Path(tempfile.mkdtemp(dir="target/rust", prefix="combo-ime-")).resolve()
    print(root, flush=True)
    options = dict(replace=replace, detail=detail, edges=edges)
    jobs, expected = plan(reference, root, **options)
    matrix = root / "matrix.json"
    entry = "Composition" if detail else "App"
    proc = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", f"examples/comboboxes/src/{entry}.rv",
                           "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                          capture_output=True)
    (root / "trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
    report = score(jobs, expected, data, hashlib.sha256(cli.read_bytes()).hexdigest(), **options)
    (root / "report.json").write_text(json.dumps(report, indent=2))
    print(len(jobs), "cases,", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
