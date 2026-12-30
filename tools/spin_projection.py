"""Compare both opt-in Rust projections without changing strict reports."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import subprocess

from context_suite import OUTPUT, digest


def require(ok, where):
    if not ok:
        raise ValueError(f"Invalid spin AX evidence at {where}")


def read(path):
    return json.loads(path.read_bytes())


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def observations(name, reference, cases):
    """Pair every reading with the original browser record, including matches."""
    for key, case in cases.items():
        ref = read(reference / f"{key}.json")["states"]
        empty = name.startswith("spin_empty")
        rows = case if empty else case["samples"]
        for i, (row, expected) in enumerate(zip(rows, ref, strict=True)):
            require(row["action"] == expected["action"], (name, key, i))
            if empty:
                require(len(row["inputs"]) == 4, (name, key, i))
                for item, target in zip(row["inputs"], expected["inputs"], strict=True):
                    where = [key, i, target["label"], "ax"]
                    require(item["label"] == target["label"], where)
                    yield where, item["raw"], target["raw"], item["ax"], target["ax"]
            else:
                where = [key, i, "accessibleValueNow"]
                item = row["observed"]
                require(row["expected"]["accessibleValueNow"] == expected["accessibleValue"], where)
                yield where, item["ariaValueNow"], expected["raw"], item["accessibleValueNow"], expected["accessibleValue"]


def compare(exe, samples, readings=None):
    """Compare verified (raw, native, expected) rows using the public example."""
    stream = []
    for raw, native, expected in samples:
        require(number(expected) and (native is None or number(native)), (raw, native, expected))
        require((raw is None) == (native is None), (raw, native))
        require(raw is None or (isinstance(raw, str) and not {"\n", "\r"}.intersection(raw)), raw)
        stream.append(("-" if native is None else str(native)) + "\t" + ("-" if raw is None else "+" + raw))
    require(stream, exe)
    result = subprocess.run([exe.resolve(strict=True)], input=("\n".join(stream) + "\n").encode(),
                            stdout=subprocess.PIPE, check=True)
    counts = Counter()
    for (raw, native, expected), line in zip(samples, result.stdout.splitlines(), strict=True):
        original, defaulted, chrome = json.loads(line)
        require(original == native and (native is None or number(original)), line)
        require(number(defaulted) and number(chrome), line)
        require(defaulted == (0 if native is None else native), line)
        binary32, = struct.unpack("<f", struct.pack("<f", defaulted))
        require(chrome == binary32, line)
        counts["strict"] += native != expected
        counts["default"] += defaulted != expected
        counts["chrome"] += chrome != expected
        if readings is not None:
            readings.append(dict(ariaValueNow=raw, accessibleValueNow=original, or_zero=defaulted,
                                 chrome=chrome, chromeReference=expected))
    print("Spin AX adapter", digest(exe), len(samples), "readings", dict(counts))
    return counts


def append_samples(name, reference, child, samples, locations):
    """Only project readings whose raw attributes and strict issue list agree."""
    strict = []
    for where, raw, target_raw, native, expected in observations(name, reference, child["cases"]):
        require(raw == target_raw, (name, where))
        samples.append((raw, native, expected))
        if locations is not None:
            locations.append((name, where))
        if native != expected:
            strict.append([*where, native, expected])
    recorded = [x for x in child["issues"] if x[-3] in ("ax", "accessibleValueNow")]
    require(strict == recorded, name)


def project_capture(exe, name, reference, folder):
    """Save optional projections separately, preserving every non-numeric failure."""
    path = folder / "report.json"
    child = read(path)
    samples, locations, rows = [], [], []
    append_samples(name, reference, child, samples, locations)
    counts = compare(exe, samples, rows)
    for (group, where), row in zip(locations, rows, strict=True):
        row.update(group=group, where=where)
    other = len(child["issues"]) - counts["strict"]
    result = dict(adapter=digest(exe), strictReport=digest(path), cli=child["cli"],
                  references={key: digest(reference / f"{key}.json") for key in child["cases"]},
                  numericDifferences=counts, nonNumericDifferences=other,
                  remainingAssertions={key: other + count for key, count in counts.items()},
                  readings=rows)
    (folder / "spin-ax.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


def project(exe, index, folder, details=None):
    """Run after audit_suite validates the pinned index and all report digests."""
    specs = read(index)
    locations = []
    samples = []
    for name, entry in read(folder / "report.json")["cases"].items():
        if not name.startswith(("spin_empty", "spin_edit")):
            continue
        ref, = specs[name]["references"]
        child = read(Path(entry["report"]))
        append_samples(name, OUTPUT / ref, child, samples, locations if details is not None else None)
    scores = compare(exe, samples, details)
    if details is not None:
        for (name, where), row in zip(locations, details, strict=True):
            row.update(group=name, where=where)
    return scores
