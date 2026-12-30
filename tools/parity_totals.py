"""Audit saved comparison reports. Counts describe assertions, not unique bugs."""
from collections import Counter
import argparse
import json
import ruvis_pin
from pathlib import Path
import subprocess
import sys
import tempfile

from context_suite import OUTPUT, baseline, digest
from parity_replay import CASES, IME_EVENTS, IME_SUPPLEMENT, MOTION_SUPPLEMENT, SPIN_SUPPLEMENT, validate_coverage

SUITES = {"main": CASES, "spin": SPIN_SUPPLEMENT, "ime": IME_SUPPLEMENT,
          "events": IME_EVENTS, "motion": MOTION_SUPPLEMENT}


def require(ok, what):
    if not ok:
        raise ValueError(str(what))


def load(path):
    return json.loads(path.read_bytes())


def audit_suite(schema, index, folder, *, load=load, digest=digest, baseline=baseline):
    report = load(folder / "report.json")
    require(report["host"]["revision"] == ruvis_pin.REV, "Historical Ruvis report")
    specs = load(index)
    require(not report["pending"] and not report["incomplete"], folder)
    require(report["index"] == digest(index), index)
    require(schema.keys() == specs.keys() == report["cases"].keys(), folder)
    count = 0
    for name, (flags, nrefs) in schema.items():
        entry = report["cases"][name]
        spec = specs[name]
        require(spec["flags"] == list(flags) and len(spec["references"]) == nrefs, name)
        for ref, hashes in spec["references"].items():
            source = (OUTPUT / ref).resolve(strict=True)
            require(source.parent == OUTPUT.resolve() and baseline(source) == hashes, ref)
        path = Path(entry["report"])
        require(digest(path) == entry["reportSha256"], path)
        traces = list(path.parent.glob("*trace.json"))
        require(traces and set(entry["pins"]) == {t.name for t in traces}, path)
        for trace in traces:
            receipt = trace.with_suffix(".pin.json")
            require(entry["pins"][trace.name] == digest(receipt), receipt)
            ruvis_pin.check_record(receipt, trace)
        child = load(path)
        validate_coverage(name, child)
        require(child["cli"].lower() == report["host"]["cli"].lower(), path)
        require(len(child["cases"]) == entry["samples"], name)
        require(len(child["issues"]) == entry["count"] and entry["exit"] == int(bool(child["issues"])), name)
        count += len(child["issues"])
    require(count == report["failed_checks"], folder)
    return report["host"], count


def audit_tags(capture, folder, cli, *, load=load, digest=digest):
    report = load(folder / "report.json")
    require(report.get("revision") == ruvis_pin.REV, "Unpinned tag evidence")
    ruvis_pin.check_record(folder / "ruvis-pin.json", folder / "matrix.trace.json")
    path = capture / "records.json"
    require(report["reference"] == digest(path) and report["cli"].lower() == cli, folder)
    require(report["split"] is False, "Use the full key press, not the split diagnostic")
    records = load(path)["records"]
    require(len(records) == 32 and set(report["cases"]) == set(map(str, range(32))), folder)
    issues = []
    for index, record in enumerate(records):
        code = {"keydown": "D", "keyup": "U", "click": "C", "focusin": "I", "focusout": "O"}
        timeline = ""
        keys = ""
        targets = {}
        for kind, label, cancelled in record["events"]:
            k = code[kind]
            targets.setdefault(k, []).append(label)
            token = {"D": "X", "U": "Y"}.get(k, k) if cancelled else k
            timeline += token
            if k in "DUC":
                keys += token
        expected = {k: record[k] for k in ("focus", "selected", "history")}
        expected.update(bubble=f"Bubble {keys}.", timeline=timeline, targets=targets)
        row = report["cases"][str(index)]
        require(row.keys() == expected.keys(), index)
        for field, wanted in expected.items():
            if row[field] != wanted:
                issues.append([str(index), field, row[field], wanted])
    require(issues == report["issues"], folder)
    return Counter(issue[1] for issue in issues)


def write_ax_view(report, folder):
    """Render the already audited readings without changing the JSON or exit status."""
    template = Path(__file__).with_name("spin_ax.html").read_text(encoding="utf8")
    marker = "__REPORT_JSON__"
    require(template.count(marker) == 1, "AX view template")
    data = json.dumps(report, allow_nan=False).replace("<", "\\u003c")
    (folder / "index.html").write_text(template.replace(marker, data), encoding="utf8")


def numeric_by_group(rows):
    """Separate absent readings from explicit zero and decimal rounding."""
    groups = {}
    for row in rows:
        group = groups.setdefault(row["group"], dict(readings=0, absent=0, strict=0, default=0, chrome=0))
        group["readings"] += 1
        group["absent"] += row["ariaValueNow"] is None and row["accessibleValueNow"] is None
        for mode, field in (("strict", "accessibleValueNow"), ("default", "or_zero"), ("chrome", "chrome")):
            group[mode] += row[field] != row["chromeReference"]
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spin-only", action="store_true",
                        help="Audit the pinned SpinButton supplement separately. Requires --spin and --spin-ax.")
    for name in SUITES:
        parser.add_argument("--" + name, type=Path, nargs=2, metavar=("INDEX", "REPORT_DIR"), required=name == "spin")
    parser.add_argument("--tags", type=Path, nargs=2, metavar=("CAPTURE", "REPORT_DIR"))
    parser.add_argument("--spin-ax", type=Path, metavar="EXE",
                        help="Also compare both spin AX projections. Exit status still uses strict results.")
    parser.add_argument("--spin-ax-report", action="store_true",
                        help="Save per-reading results under target/rust. Requires --spin-ax.")
    args = parser.parse_args()
    if args.spin_ax_report and args.spin_ax is None:
        parser.error("--spin-ax-report requires --spin-ax")
    others = [name for name in (*SUITES, "tags") if name != "spin"]
    if args.spin_only:
        if args.spin_ax is None or any(getattr(args, name) is not None for name in others):
            parser.error("--spin-only takes --spin and --spin-ax, with optional --spin-ax-report")
        suites = {"spin": SUITES["spin"]}
    else:
        missing = ["--" + name for name in others if getattr(args, name) is None]
        if missing:
            parser.error("Missing suite arguments " + ", ".join(missing))
        suites = SUITES
    counts = {}
    builds = set()
    revisions = {}
    for name, schema in suites.items():
        host, counts[name] = audit_suite(schema, *getattr(args, name))
        builds.add(host["cli"].lower())
        revisions[name] = host["revision"]
        print(name, host["revision"], counts[name])
    require(len(builds) == 1, "Different CLI builds")
    cli = builds.pop()
    if not args.spin_only:
        tag_fields = audit_tags(*args.tags, cli)
        counts["tags"] = sum(tag_fields.values())
        print("tags", dict(tag_fields))
    total = sum(counts.values())
    print("SpinButton supplement failures" if args.spin_only else "Historical comparison failures", total)
    if args.spin_ax:
        from spin_projection import project
        rows = [] if args.spin_ax_report else None
        ax = project(args.spin_ax, *args.spin, details=rows)
        totals = {"strict": total}
        for mode in ("default", "chrome"):
            totals[mode] = total - ax["strict"] + ax[mode]
            print(f"With spin AX {mode} projection", totals[mode])
        if rows is not None:
            index, folder = args.spin
            groups = numeric_by_group(rows)
            for mode in ("strict", "default", "chrome"):
                require(sum(group[mode] for group in groups.values()) == ax[mode], mode)
            revision = revisions["spin"] if len(set(revisions.values())) == 1 else None
            report = dict(cli=cli, renderer=revision, indexedRendererRevisions=revisions,
                          spinIndex=digest(index), spinReport=digest(folder / "report.json"),
                          adapter=digest(args.spin_ax), strictBySuite=counts, remainingAssertions=totals,
                          numericDifferences=ax, numericByGroup=groups, readings=rows)
            if args.spin_only:
                report["scope"] = "spin-supplement"
            prefix = "spin-ax-only-" if args.spin_only else "spin-ax-"
            out = Path(tempfile.mkdtemp(dir=OUTPUT, prefix=prefix)) / "report.json"
            out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")
            write_ax_view(report, out.parent)
            print("Spin AX report", out)
    return int(bool(total))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, KeyError, OSError, OverflowError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        print("Invalid comparison evidence:", exc, file=sys.stderr)
        sys.exit(2)
