"""Audit archived parity reports in one process. The manifest pins a CLI SHA-256,
a renderer revision and groups keyed by suite. Each group has index, report and
sha256 (of report.json). Paths are relative to the manifest. For tags, index
points to records.json. Exit 0 for a strict pass, 1 for differences, 2 for bad evidence.
"""
import argparse
from collections import Counter
import hashlib
import json
import ruvis_pin
from pathlib import Path
import re
import sys

from parity_totals import SUITES, audit_suite, audit_tags, require

GROUPS = (*SUITES, "tags")
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError)


class Evidence:
    """Keep digests and JSON for this batch only. Release image bytes immediately."""

    def __init__(self):
        self.files = {}
        self.parsed = {}

    def read(self, path):
        path = path.resolve()
        if path not in self.files:
            raw = path.read_bytes()
            self.files[path] = hashlib.sha256(raw).hexdigest(), raw if path.suffix != ".png" else None
        return self.files[path]

    def digest(self, path):
        return self.read(path)[0]

    def load(self, path):
        path = path.resolve()
        if path not in self.parsed:
            self.parsed[path] = json.loads(self.read(path)[1])
        return self.parsed[path]

    def baseline(self, folder):
        files = {p.name: self.digest(p) for p in folder.iterdir() if p.suffix in {".json", ".png"}}
        require(files, folder)
        return files


def check(name, spec, base, cli, revision, evidence):
    index, report = (base / spec[k] for k in ("index", "report"))
    require(report.name == "report.json" and evidence.digest(report) == spec["sha256"],
            f"Invalid report path or SHA-256: {report}")
    parent = evidence.load(report)
    if name == "tags":
        require(index.name == "records.json", index)
        audit_tags(index.parent, report.parent, cli, load=evidence.load, digest=evidence.digest)
        sources = [(name, parent)]
    else:
        host, _ = audit_suite(SUITES[name], index, report.parent, load=evidence.load,
                              digest=evidence.digest, baseline=evidence.baseline)
        require(host["cli"].lower() == cli and host["revision"] == revision, f"Host mismatch: {name}")
        sources = ((key, evidence.load(Path(entry["report"]))) for key, entry in parent["cases"].items())
    cases = 0
    paths = []
    for scenario, child in sources:
        cases += len(child["cases"])
        counts = Counter(str(issue[0]) for issue in child["issues"])
        require(counts.keys() <= child["cases"].keys(), f"Unknown failed case: {scenario}")
        paths.extend(dict(scenario=scenario, case=case, assertions=n) for case, n in counts.items())
    return dict(report=spec["report"], sha256=spec["sha256"], index=spec["index"],
                indexSha256=evidence.digest(index), revision=revision,
                cases=cases, passed=cases - len(paths), failed=len(paths),
                assertions=sum(p["assertions"] for p in paths), failedPaths=paths)


def audit(manifest, only=None):
    evidence = Evidence()
    plan = evidence.load(manifest)
    cli, revision = plan["cli"].lower(), plan["revision"]
    require(revision == ruvis_pin.REV, "This manifest is outside the current Ruvis baseline")
    require(re.fullmatch("[0-9a-f]{64}", cli) and re.fullmatch("[0-9a-f]{40}([0-9a-f]{24})?", revision),
            "Invalid cli or revision in manifest")
    groups = plan["groups"]
    require(isinstance(groups, dict), "Invalid groups")
    names = only or (*GROUPS, *sorted(groups.keys() - set(GROUPS)))
    results = {}
    invalid = []
    for name in dict.fromkeys(names):
        try:
            require(name in GROUPS, f"Unknown group: {name}")
            require(name in groups, f"Missing group: {name}")
            results[name] = check(name, groups[name], manifest.parent, cli, revision, evidence)
        except ERRORS as exc:
            invalid.append(name)
            results[name] = dict(error=f"{type(exc).__name__}: {exc}")
    totals = {k: sum(group[k] for group in results.values() if "error" not in group)
              for k in ("cases", "passed", "failed", "assertions")}
    code = 2 if invalid else int(bool(totals["failed"]))
    return dict(cli=cli, revision=revision, manifestSha256=evidence.digest(manifest),
                groups=results, invalid=invalid, validTotals=totals, filesRead=len(evidence.files), exit=code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--only", choices=GROUPS, nargs="+", help="Audit only these groups")
    args = parser.parse_args()
    try:
        result = audit(args.manifest.resolve(), args.only)
    except ERRORS as exc:
        result = dict(error=f"{type(exc).__name__}: {exc}", exit=2)
    print(json.dumps(result, indent=2, allow_nan=False))
    return result["exit"]


if __name__ == "__main__":
    sys.exit(main())
