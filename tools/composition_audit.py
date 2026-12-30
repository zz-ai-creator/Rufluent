"""Audit composition event order separately from strict browser comparisons."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

from context_suite import OUTPUT, digest


def audit(rows):
    # UI Events 3.6.7 and Input Events Level 2, event order during composition.
    issues = []
    active = False
    updates = 0
    starts = 0
    for i, row in enumerate(rows):
        event, kind, data, composing, cancelable, _, _, _ = row
        if event == "compositionstart":
            starts += 1
            if active or not cancelable:
                issues.append([i, "start", active, cancelable])
            active = True
        elif event in ("compositionupdate", "compositionend"):
            if not active:
                issues.append([i, "outside composition", event])
            if cancelable:
                issues.append([i, "cancelable", event])
            if event == "compositionend":
                active = False
                continue
            updates += 1
            for j, expected in enumerate(("beforeinput", "input"), 1):
                if i+j >= len(rows) or rows[i+j][0] != expected:
                    issues.append([i, "missing after update", expected])
                elif rows[i+j][2] != data:
                    issues.append([i+j, "data", rows[i+j][2], data])
        elif event in ("beforeinput", "input"):
            if active or kind == "insertCompositionText":
                if not active or not composing or cancelable or kind != "insertCompositionText":
                    issues.append([i, "composition input", active, kind, composing, cancelable])
                at = i - (1 if event == "beforeinput" else 2)
                if at < 0 or rows[at][0] != "compositionupdate":
                    issues.append([i, "missing update", event])
        else:
            raise ValueError(f"Unexpected event {event}")
    if starts != 1 or not updates or active:
        issues.append(["session", starts, updates, active])
    return issues


def inspect_group(reference, report_file, replace):
    report = json.loads(report_file.read_bytes())
    keys = (["caretCommit", "caretCancel", "rangeCommit", "rangeCancel"] if replace
            else ["ArrowRight", "ArrowDown", "Enter", "Escape"])
    cases, mismatch, files = {}, [], {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            prefix = f"{theme}-{scale}"
            path = reference / (prefix + ".json")
            files[path.name] = digest(path)
            source = json.loads(path.read_bytes())
            if source["version"] != "9.75.0" or list(source["cases"]) != keys:
                raise ValueError("Unexpected reference")
            for key, trace in source["cases"].items():
                name = f"{prefix}-{key}"
                web = [r[:8] for r in trace if r[0] not in ("keydown", "keyup")]
                native = report["cases"][name]
                if len(web) != (15 if replace else 8) or not native:
                    raise ValueError(f"Missing events in {name}")
                if native != web:
                    mismatch.append([name, "editing events", native, web])
                cases[name] = {"native": audit(native), "browser": audit(web)}
    if set(cases) != set(report["cases"]) or mismatch != report["issues"]:
        raise ValueError("Report and supplied recording disagree")
    totals = {key: sum(len(c[key]) for c in cases.values()) for key in ("native", "browser")}
    return dict(source=digest(report_file), references=files, totals=totals, cases=cases), mismatch


def batch_audit(batch, keys, replacement):
    """Recreate the three Composition.rv plans in scratch space, without a host."""
    import combobox_ime as ime
    from combobox_interleave import read, verify_steps

    batch = batch.resolve()
    manifest = read(batch / "batch.json")
    entry = "examples/comboboxes/src/Composition.rv"
    groups = manifest["groups"]
    if manifest.get("incomplete", {}) != {} or set(groups) != set(manifest["references"]):
        raise ValueError("Incomplete ComboBox batch")
    cli = manifest["cli"]
    if len(cli) != 64 or bytes.fromhex(cli).hex() != cli:
        raise ValueError("Invalid CLI digest")
    host = manifest["hosts"][entry]
    root = Path(host["capture"])
    receipt = root / "capture.json"
    if host["cases"] != 48 or digest(receipt) != host["sha256"]:
        raise ValueError("Unexpected Composition.rv capture")
    capture = read(receipt)
    source = capture["source"]
    if (capture["package"] != "rufluent-comboboxes" or capture["cli"] != cli
            or capture["renderer"] != manifest["renderer"] or source["path"].replace("\\", "/") != entry
            or source["sha256"] != manifest["inputs"][entry]):
        raise ValueError("Capture and batch identity differ")

    matrix = read(root / "matrix.json")
    trace = read(root / "trace.json")
    if not trace["ok"] or len(matrix) != 48 or len(trace["cases"]) != 48:
        raise ValueError("Incomplete Composition.rv trace")
    hashes = {name: digest(root / name) for name in ("matrix.json", "trace.json")}
    summaries = {}
    rows = zip(matrix, trace["cases"], strict=True)
    for tag, ref in (("detail", keys), ("replaceDetail", replacement), ("detailEdges", keys)):
        pins = {p.name: digest(p) for p in ref.glob("*.json")}
        if pins != manifest["references"][tag]:
            raise ValueError(f"Reference files changed for {tag}")
        spec = dict(detail=True, replace=tag == "replaceDetail", edges=tag == "detailEdges")
        with tempfile.TemporaryDirectory(dir=OUTPUT) as scratch:
            jobs, expected = ime.plan(ref, Path(scratch), **spec)
            cases = []
            for job in jobs:
                action, case = next(rows)
                key = tag + "-" + job["id"]
                script = root / (key + ".json")
                hashes[script.name] = digest(script)
                if (action != dict(job, id=key, scenario=str(script)) or case["id"] != key
                        or case["exitCode"] != 0 or read(script) != read(Path(job["scenario"]))):
                    raise ValueError(f"Unexpected matrix, scenario or case for {key}")
                verify_steps(action, case["result"], entry, root)
                cases.append(dict(id=job["id"], result=case["result"]))
            recomputed = ime.score(jobs, expected, {"cases": cases}, cli, **spec)
        report_file = batch / tag / "report.json"
        if read(report_file) != recomputed:
            raise ValueError(f"{tag} report differs from trace")
        summary, mismatch = inspect_group(ref, report_file, spec["replace"])
        steps = sum(len(c["result"]["steps"]) for c in cases)
        counts = dict(cases=len(cases), steps=steps, issues=len(mismatch), fields=None,
                      finalIssues=0, unavailable=0)
        if groups[tag] != counts:
            raise ValueError(f"Unexpected batch counts for {tag}")
        summary.update(steps=steps, strictMismatches=[item[0] for item in mismatch])
        summaries[tag] = summary
    if capture["hashes"] != hashes:
        raise ValueError("Capture hash mismatch for matrix, trace or scenarios")
    totals = {side: sum(g["totals"][side] for g in summaries.values()) for side in ("native", "browser")}
    return dict(source=digest(batch / "batch.json"), cli=cli, capture=host, groups=summaries, totals=totals,
                paths=len(matrix), steps=sum(g["steps"] for g in summaries.values()),
                strictMismatches=sum(len(g["strictMismatches"]) for g in summaries.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, nargs="?")
    parser.add_argument("report", type=Path, nargs="?")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--batch", type=Path, nargs=3, metavar=("BATCH", "KEYS", "REPLACE"))
    args = parser.parse_args()
    try:
        if args.batch:
            if args.reference or args.report or args.replace:
                parser.error("--batch cannot be combined with a single report or --replace")
            result = batch_audit(*args.batch)
            strict = result["strictMismatches"]
        else:
            if not args.reference or not args.report:
                parser.error("Supply reference and report, or --batch BATCH KEYS REPLACE")
            result, mismatch = inspect_group(args.reference, args.report, args.replace)
            strict = len(mismatch)
        out = Path(tempfile.mkdtemp(dir=OUTPUT, prefix="composition-audit-"))
        (out / "report.json").write_text(json.dumps(result, indent=2))
        print(out, result["totals"], "strict mismatches", strict)
        return int(bool(result["totals"]["native"]))
    except (AssertionError, AttributeError, IndexError, KeyError, OSError, RuntimeError,
            StopIteration, TypeError, ValueError) as exc:
        print("Incomplete composition evidence:", repr(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
