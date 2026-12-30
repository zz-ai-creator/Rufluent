"""Compare SpinButton groups in one matrix per entry or rescore whole archives."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from ruvis_pin import renderer_path
import time
from typing import NamedTuple

import spin_edit
import spin_empty
import spin_hold
import spin_limit
import spin_limits
import spin_release
from spin_projection import append_samples, compare
from spin_semantics import validate
from visual_matrix import VisualMatrix, digest


class Job(NamedTuple):
    group: str
    reference: Path
    suite: object
    flags: dict
    key: str
    theme: str
    scale: int
    expected: object
    steps: list


def read(path):
    return json.loads(path.read_bytes())


def write(path, content):
    path.write_text(json.dumps(content, indent=2), encoding="utf8")


def inputs(renderer):
    files = [Path("Cargo.toml"), Path("Cargo.lock"), Path("crates/rufluent/ruvue-generated/views.rs"),
             Path("examples/spins/target/ruvue/dynamic.rs"), Path("examples/spins/release.json")]
    for root in (Path("crates/rufluent"), Path("examples/spins"), renderer):
        files.append(root / "Cargo.toml")
        files.extend(f for f in (root / "src").rglob("*") if f.is_file())
    return {p.as_posix(): digest(p) for p in sorted(files)}


def suites(args):
    if args.edit:
        yield "spin_edit", args.edit[0], spin_edit, {}
        yield "spin_edit_formatted", args.edit[1], spin_edit, dict(formatted=True)
        yield "spin_edit_decimals", args.edit[2], spin_edit, dict(decimals=True)
    if args.empty:
        yield "spin_empty", args.empty[0], spin_empty, {}
        yield "spin_empty_editing", args.empty[1], spin_empty, dict(editing=True)
        yield "spin_empty_pointer", args.empty[2], spin_empty, dict(pointer=True)
    if args.hold:
        yield "spin_hold", args.hold[0], spin_hold, {}
        yield "spin_limit", args.hold[2], spin_limit, {}
    if args.safety:
        yield "spin_limits", args.safety, spin_limits, {}
        yield "spin_contacts", args.safety, spin_release, dict(pass_through=True)
        yield "spin_release", args.safety, spin_release, dict(pass_through=False)


def entry_for(suite, flags):
    if suite is spin_limits or (suite is spin_release and flags["pass_through"]):
        return "Limits"
    if suite is spin_release:
        return "Release"
    return "Empty" if suite is spin_empty else "App"


def scenarios(args, reference, suite, flags):
    if suite is spin_limits:
        for key, theme, scale, steps, case in spin_limits.plans(reference):
            yield key, theme, scale, case, steps
        return
    if suite is spin_release:
        for key, theme, scale, steps in spin_release.plans(**flags):
            yield key, theme, scale, None, steps
        return
    if suite is spin_limit:
        for ms in (150, 600):
            steps, expected = spin_limit.scenario(reference, ms, False)
            yield str(ms), "light", 1, expected, steps
        return
    for theme, scale in product(("light", "dark"), (1, 2)):
        if suite is spin_hold:
            key, expected, steps = suite.plan(theme, scale, reference, args.hold[1])
        else:
            key, expected, steps = suite.plan(reference, theme, scale, **flags)
        yield key, theme, scale, expected, steps


def run_host(args, source, jobs, saved, separate):
    argv = [str(args.cli), str(args.renderer), str(jobs[0].reference)]
    if saved is not None:
        root = Path(saved["capture"])
        if digest(root / "capture.json") != saved["sha256"]:
            raise ValueError(f"Capture changed in {root}")
        argv += ["--recheck", str(root)]
    matrix = VisualMatrix("spins", argv, prefix="spin-host")
    for job in jobs:
        key = job.key if separate else job.group + "-" + job.key
        matrix.add(key, job.theme, job.scale, job.steps)
    raw = matrix.run(source=source, release=args.release)
    assert len(raw) == len(jobs)
    print(source or "App.rv", len(raw), "cases", flush=True)
    return dict(capture=str(matrix.root), sha256=digest(matrix.root / "capture.json"),
                cases=len(jobs)), raw


def score(jobs, raw, mode, reports, numeric):
    for job, data in zip(jobs, raw.values(), strict=True):
        name, _, suite, flags, key, _, _, expected, actions = job
        report = reports[name]
        steps = data["steps"]
        assert data["execution"] == mode and data["behavior"] == "rust" and not data["requiresVm"]
        assert all(step["ok"] for step in steps)
        assert [s["action"] for s in steps] == [next(iter(a)) for a in actions], (name, key)
        if suite is spin_limits:
            check = suite.score(data, key, expected, report)
            report.setdefault("release", {})[key] = check
            if not (check["nativeQuiet"] and check["pointerUpAtRelease"]):
                report["issues"].append([key, "releaseSafety", check])
        elif suite is spin_release:
            report["cases"][key] = len(steps)
        elif suite is spin_hold:
            report["execution"] = mode
            suite.compare(key, expected, actions, data, report)
        elif suite is spin_limit:
            suite.score(key, data, False, expected, report)
        else:
            suite.compare(data, key, expected, actions, report, **flags)
            for step in steps:
                if step["action"] == "inspect":
                    numeric[validate(step["semantics"])] += 1
                elif step["action"] == "tree":
                    for node in step["elements"]:
                        if node["role"] == "SpinButton":
                            numeric[validate(node)] += 1


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--edit", nargs=3, type=Path, metavar=("PLAIN", "FORMATTED", "DECIMALS"))
    parser.add_argument("--empty", nargs=3, type=Path, metavar=("KEYS", "EDITING", "POINTER"))
    parser.add_argument("--hold", nargs=3, type=Path, metavar=("TIMERS", "POINTER", "LIMIT"))
    parser.add_argument("--safety", type=Path, metavar="LIMITS", help="Add document capture and multi-pointer holds")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--spin-ax", type=Path, help="Check the optional adapter in one additional pass")
    previous = parser.add_mutually_exclusive_group()
    previous.add_argument("--recheck", type=Path, help="Recheck a combined run against its input hashes")
    previous.add_argument("--archives", type=Path, help="JSON index of the six separate editing captures")
    args = parser.parse_args()
    if not (args.edit or args.empty or args.hold or args.safety):
        parser.error("Supply --edit, --empty, --hold or --safety")
    if args.spin_ax and not (args.edit or args.empty):
        parser.error("--spin-ax requires numeric snapshots")
    if args.archives and (args.hold or args.safety):
        parser.error("--archives accepts edit and empty groups only")

    start = time.monotonic()
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-batch-")).resolve()
    print(out, flush=True)
    mode = "static-rust" if args.release else "rust-view"
    renderer = renderer_path(args.renderer)
    specs = list(suites(args))
    references = list(dict.fromkeys(ref for _, ref, _, _ in specs)) + ([args.hold[1]] if args.hold else [])

    def pins():
        return dict(cli=digest(args.cli), renderer=str(renderer), execution=mode,
                    inputs=None if args.archives else inputs(renderer),
                    references=[{p.name: digest(p) for p in sorted(ref.glob("*.json"))} for ref in references])

    evidence = pins()
    hosts = {}
    reports = {}
    for name, ref, suite, flags in specs:
        reports[name] = dict(cli=evidence["cli"], cases={}, issues=[])
        entry = name if args.archives else entry_for(suite, flags)
        for job in scenarios(args, ref, suite, flags):
            hosts.setdefault(entry, []).append(Job(name, ref, suite, flags, *job))
    saved = {}
    if args.recheck:
        old = read(args.recheck / "batch.json")
        for field in evidence:
            if old[field] != evidence[field]:
                raise ValueError(f"Batch {field} changed")
        saved = old["hosts"]
    if args.archives:
        saved = read(args.archives)
    if args.recheck or args.archives:
        if not isinstance(saved, dict) or set(saved) != set(hosts) or not all(
                isinstance(value, dict) and value.get("capture") and value.get("sha256")
                for value in saved.values()):
            raise ValueError("Expected exactly one capture per selected host")

    receipts, groups = {}, {}
    numeric = Counter()
    for entry, jobs in hosts.items():
        host = entry_for(jobs[0].suite, jobs[0].flags)
        source = None if host == "App" else f"examples/spins/src/{host}.rv"
        receipts[entry], raw = run_host(args, source, jobs, saved.get(entry), bool(args.archives))
        score(jobs, raw, mode, reports, numeric)
    if pins() != evidence:
        raise ValueError("SpinButton inputs changed during comparison")
    samples, locations = [], []
    for name, ref, suite, _ in specs:
        report = reports[name]
        path = out / (name + ".json")
        write(path, report)
        if args.archives:
            archive = Path(saved[name]["capture"]) / "report.json"
            if digest(archive) != saved[name]["report"] or read(archive) != read(path):
                raise ValueError(f"Archived strict report differs for {name}")
        if suite in (spin_edit, spin_empty) and args.spin_ax:
            append_samples(name, ref, report, samples, locations)
        steps = sum(len(job.steps) for jobs in hosts.values() for job in jobs if job.group == name)
        groups[name] = dict(cases=len(report["cases"]), steps=steps, sha256=digest(path),
                            issues=len(report["issues"]), failed=len({i[0] for i in report["issues"]}))
    if args.recheck:
        if groups != old["groups"] or numeric != old["numeric"] or receipts != old["hosts"]:
            raise ValueError("Recomputed strict reports differ from the saved batch")
        for name, group in groups.items():
            if digest(args.recheck / (name + ".json")) != group["sha256"]:
                raise ValueError(f"Saved {name} report changed")
    if args.spin_ax:
        rows = []
        assert len(samples) == numeric.total()
        counts = compare(args.spin_ax, samples, rows)
        for (name, where), row in zip(locations, rows, strict=True):
            row.update(group=name, where=where)
        write(out / "spin-ax.json", dict(adapter=digest(args.spin_ax), counts=counts, readings=rows))
    totals = {k: sum(row[k] for row in groups.values()) for k in ("cases", "steps", "issues", "failed")}
    if args.recheck and totals != old["totals"]:
        raise ValueError("Saved totals differ from the recomputed counts")
    evidence.update(hosts=receipts, groups=groups, totals=totals, numeric=numeric,
                    archives=digest(args.archives) if args.archives else None,
                    recheck=str(args.recheck.resolve()) if args.recheck else None,
                    seconds=round(time.monotonic() - start, 3))
    write(out / "batch.json", evidence)
    print(len(hosts), "matrices", totals, numeric, evidence["seconds"], "s")
    return int(bool(totals["issues"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, AssertionError, IndexError, TypeError, KeyError, ValueError, RuntimeError,
            OverflowError, subprocess.SubprocessError) as err:
        print("Invalid SpinButton evidence:", repr(err), file=sys.stderr)
        raise SystemExit(2)
