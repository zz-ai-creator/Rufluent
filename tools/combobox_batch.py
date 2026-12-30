"""Run the editable ComboBox comparisons by entry, or rescore a whole saved batch."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys
import tempfile
import time

import combobox_ime as ime
import combobox_interleave as edits
from combobox_interleave import digest, read, write
from visual_matrix import VisualMatrix
from ruvis_pin import renderer_path

ERRORS = (AssertionError, KeyError, IndexError, OSError, TypeError, ValueError, RuntimeError)


def sources(renderer):
    renderer = renderer_path(renderer)
    # Keep the generated library and example inputs in the evidence, including CSS.
    files = [Path("Cargo.toml"), Path("Cargo.lock")]
    for root in (Path("crates/rufluent"), Path("examples/comboboxes")):
        files.append(root / "Cargo.toml")
        files.extend(p for p in (root / "src").rglob("*") if p.is_file())
    files += [Path("crates/rufluent/ruvue-generated/views.rs"),
              Path("examples/comboboxes/target/ruvue/dynamic.rs")]
    files.append(renderer / "Cargo.toml")
    files.extend(p for p in (renderer / "src").rglob("*") if p.is_file())
    return {p.as_posix(): digest(p) for p in sorted(files)}


def interleave(data, jobs, refs, manifest, folder, cli_hash):
    result = dict(cli=cli_hash, reference=manifest["reference"], cases={}, issues=[],
                  failures=[], finalDom={"cases": {}})
    for group, items in jobs.items():
        for job in items:
            key = job["id"]
            raw = data[key]
            edits.verify_steps(job, raw, manifest["entries"][group]["file"], folder)
            edits.compare(key, raw, refs[key], result)
    edits.summarize(result)
    result["byField"] = dict(Counter(i[2] for i in result["issues"]))
    result["measured"] = sum(len(c["states"]) for c in result["cases"].values())
    assert result["measured"] == manifest["states"]
    return result


def run_host(args, old, entry, items, raw):
    """Preserve the original scenario keys when splitting a shared matrix."""
    argv = [str(args.cli), str(args.renderer), str((args.interleave or args.ime)[0])]
    if args.recheck is not None:
        saved = old["hosts"][entry]
        if type(saved["cases"]) is not int or saved["cases"] != len(items):
            raise ValueError(f"Saved case count differs for {entry}")
        source = Path(saved["capture"])
        if digest(source / "capture.json") != saved["sha256"]:
            raise ValueError(f"Capture changed for {entry}")
        argv += ["--recheck", str(source)]
    matrix = VisualMatrix("comboboxes", argv, prefix="combo-host")
    for tag, job in items:
        key = tag + "-" + job["id"]
        matrix.add(key, job["theme"], job["scale"], read(Path(job["scenario"])), job.get("motion"))
    cases = matrix.run(source=Path(entry))
    assert len(cases) == len(items)
    for (tag, job), action in zip(items, matrix.jobs, strict=True):
        key = job["id"]
        item = cases[tag + "-" + key]
        assert key not in raw[tag]
        edits.verify_steps(action, item, entry, matrix.root)
        raw[tag][key] = item
    return dict(capture=str(matrix.root), cases=len(items), sha256=digest(matrix.root / "capture.json"))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--interleave", nargs=2, type=Path, metavar=("GENERAL", "COMPOSE"))
    parser.add_argument("--ime", nargs=4, type=Path, metavar=("KEYS", "DETAIL", "REPLACE", "REPLACE_DETAIL"))
    parser.add_argument("--recheck", type=Path, help="Rescore all selected cases without running a host")
    args = parser.parse_args()
    if not args.interleave and not args.ime:
        parser.error("Supply --interleave, --ime or both")
    start = time.monotonic()
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="combo-batch-")).resolve()
    print(out, flush=True)
    old = read(args.recheck / "batch.json") if args.recheck else None
    if args.recheck and not isinstance(old, dict):
        raise ValueError("Expected a saved batch manifest")
    renderer = renderer_path(args.renderer)
    evidence = dict(cli=digest(args.cli), renderer=str(renderer), inputs=sources(renderer), references={}, hosts={})
    suites = {}
    by_entry = {}
    counts = {}
    interleaved = ("general", "compose") if args.interleave else ()
    for tag, ref in zip(interleaved, args.interleave or (), strict=True):
        folder = out / tag
        folder.mkdir()
        manifest, groups, refs = edits.plan(ref, folder, composition=tag == "compose")
        suites[tag] = (groups, refs, manifest)
        evidence["references"][tag] = manifest
        for group, jobs in groups.items():
            entry = manifest["entries"][group]["file"]
            by_entry.setdefault(entry, []).extend((tag, job) for job in jobs)
    if args.ime:
        for tag, index in (("ime", 0), ("detail", 1), ("replace", 2), ("replaceDetail", 3),
                           ("imeEdges", 0), ("detailEdges", 1)):
            folder = out / tag
            folder.mkdir()
            ref = args.ime[index]
            options = dict(replace=index in (2, 3), detail=index in (1, 3), edges=tag.endswith("Edges"))
            jobs, expected = ime.plan(ref, folder, **options)
            suites[tag] = (jobs, expected, options)
            evidence["references"][tag] = {p.name: digest(p) for p in sorted(ref.glob("*.json"))}
            entry = "examples/comboboxes/src/" + ("Composition.rv" if options["detail"] else "App.rv")
            by_entry.setdefault(entry, []).extend((tag, job) for job in jobs)
    incomplete = {}
    if old is not None:
        for field in ("cli", "renderer", "inputs"):
            if evidence[field] != old[field]:
                raise ValueError(f"Batch {field} changed")
        # Early complete batches did not write an empty incomplete map.
        if old.get("incomplete", {}) != {}:
            incomplete["batch"] = dict(groups=[], reason="Saved batch was incomplete")
        # Missing entries are reported individually below so other groups can still run.
        for field, planned in (("hosts", by_entry), ("groups", suites), ("references", suites)):
            saved = old.get(field)
            if not isinstance(saved, dict):
                incomplete[field] = dict(groups=[], reason=f"Missing or invalid {field}")
            elif extra := sorted(saved.keys() - planned.keys()):
                incomplete[field] = dict(groups=[], reason=f"Unexpected {field}: {extra}")
    raw = {name: {} for name in suites}
    for entry, items in by_entry.items():
        try:
            evidence["hosts"][entry] = run_host(args, old, entry, items, raw)
            print(entry, len(items), "cases", flush=True)
        except ERRORS as error:
            if old is None:
                raise
            # A damaged capture must not hide the results of independent hosts.
            incomplete[entry] = dict(groups=sorted({tag for tag, _ in items}), reason=repr(error))
    skipped = {tag for issue in incomplete.values() for tag in issue["groups"]}
    for tag, (jobs, expected, spec) in suites.items():
        if tag in skipped:
            continue
        group = raw[tag]
        try:
            if old is not None and old["references"][tag] != evidence["references"][tag]:
                raise ValueError(f"Batch reference changed for {tag}")
            if tag in ("general", "compose"):
                report = interleave(group, jobs, expected, spec, out / tag, evidence["cli"])
            else:
                data = {"cases": [dict(id=k, result=r) for k, r in group.items()]}
                report = ime.score(jobs, expected, data, evidence["cli"], **spec)
            path = out / tag / "report.json"
            write(path, report)
            dom = report.get("finalDom", {})
            count = dict(cases=len(group), steps=sum(len(r["steps"]) for r in group.values()),
                         issues=len(report["issues"]), fields=report.get("byField"),
                         finalIssues=len(dom.get("issues", [])), unavailable=dom.get("unavailable", 0))
            if old is not None:
                if json.dumps(old["groups"][tag], sort_keys=True) != json.dumps(count, sort_keys=True):
                    raise ValueError(f"Saved {tag} totals differ")
                if digest(args.recheck / tag / "report.json") != digest(path):
                    raise ValueError(f"Saved {tag} report differs")
        except ERRORS as error:
            if old is None:
                raise
            incomplete[tag] = dict(groups=[tag], reason=repr(error))
            continue
        counts[tag] = count
        print(tag, count, flush=True)
    assert sources(renderer) == evidence["inputs"] and digest(args.cli) == evidence["cli"]
    evidence["incomplete"] = incomplete
    evidence["groups"] = counts
    evidence["recheck"] = str(args.recheck.resolve()) if args.recheck else None
    evidence["seconds"] = round(time.monotonic() - start, 3)
    write(out / "batch.json", evidence)
    print(len(evidence["hosts"]), "entries,", sum(v["cases"] for v in counts.values()), "cases,",
          sum(v["steps"] for v in counts.values()), "steps,", evidence["seconds"], "s")
    if incomplete:
        print("Incomplete", incomplete)
        return 2
    return int(any(v["issues"] or v["finalIssues"] or v["unavailable"] for v in counts.values()))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ERRORS as exc:
        print("Incomplete ComboBox evidence:", repr(exc), file=sys.stderr)
        raise SystemExit(2)
