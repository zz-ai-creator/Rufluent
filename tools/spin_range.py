"""Explain AX serialization independently. Never rewrite strict replay results."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

if not __debug__:
    raise RuntimeError("Enable assertions")


def f32(n):
    return struct.unpack("<f", struct.pack("<f", n))[0]


def controls(exe, samples):
    import subprocess
    from spin_projection import compare

    assert compare(exe, samples)["chrome"] == 0
    invalid = ["0\t-", "-\t+0", "-\t+", "nan\t+1", "inf\t+0", "1e100\t+1e100", "0", "-\t"]
    for line in invalid:
        result = subprocess.run([exe.resolve(strict=True)], input=(line + "\n").encode(), capture_output=True)
        assert result.returncode == 1 and not result.stdout, line
    print(len(invalid), "invalid adapter inputs rejected")


def probe(folder, exe=None):
    samples = []
    baseline = None
    values = {}
    numbers = [None, "", " ", "abc", "0", "0.2", "-9", "9", "4.25", "2e-1",
               "0.1", "2.01", "0.3", "3.14", "4.9999", "0.01"]
    ranges = [(None, None), (3, 7), (-7, -3), (-1, 1), (3, None), (None, -3), (0.1, 0.3)]
    for theme in ("light", "dark"):
        for scale in (1, 2):
            data = json.loads((folder / f"{theme}-{scale}.json").read_bytes())
            if baseline is None:
                baseline = data
            assert data == baseline
            initial, mutated, restored = data["rows"]
            assert initial == restored
            for rows, reset in ((initial, False), (mutated, True), (restored, False)):
                cases = [(a, b, "5" if reset else v) for a, b in ranges for v in numbers]
                for index, (row, (lo, hi, raw)) in enumerate(zip(rows, cases, strict=True)):
                    assert (row["min"], row["max"], row["raw"]) == (lo, hi, raw)
                    assert row["label"] == f"Quantity {index}"
                    props = row["properties"]
                    for name, bound in (("valuemin", lo), ("valuemax", hi)):
                        assert props[name] == {"type": "number", "value": f32(bound or 0)}
                    assert props["valuetext"] == {"type": "string", "value": "Pending"}
                    value = 0 if raw in (None, "", " ", "abc") else float(raw)
                    if raw is not None:
                        if lo is not None:
                            value = max(value, lo)
                        if hi is not None:
                            value = min(value, hi)
                    assert row["ax"] == {"type": "number", "value": f32(value)}, row
                    samples.append((raw, None if raw is None else value, row["ax"]["value"]))
                    if lo is None and hi is None and not reset:
                        values[raw] = row["ax"]["value"]
    print(data["browser"], len(initial) * 3 * 4, "browser observations")
    if exe is not None:
        controls(exe, samples)
    return values


def audit(path, values):
    replay = json.loads((path / "report.json").read_bytes())
    assert not replay["pending"] and not replay["incomplete"]
    assert all(name in replay["cases"] for name in (
        "spin_empty", "spin_empty_pointer", "spin_empty_editing",
        "spin_edit_formatted", "spin_edit_decimals", "spin_limit"))
    counts = Counter()
    for name, entry in replay["cases"].items():
        data = Path(entry["report"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["reportSha256"]
        report = json.loads(data)
        assert len(report["issues"]) == entry["count"]
        for issue in report["issues"]:
            reason = "other"
            if name.startswith("spin_empty") and issue[3:] == ["ax", None, values[None]]:
                key, index, label = issue[:3]
                item, = [r for r in report["cases"][key][index]["inputs"] if r["label"] == label]
                if item["raw"] is None and item["ax"] is None:
                    reason = "absent"
            elif name.startswith("spin_edit") and issue[2] == "accessibleValueNow":
                key, index, _, native, chrome = issue
                sample = report["cases"][key]["samples"][index]
                assert sample["observed"]["accessibleValueNow"] == native
                assert sample["expected"]["accessibleValueNow"] == chrome
                raw = sample["observed"]["ariaValueNow"]
                if raw in values and raw is not None and native == float(raw) and chrome == values[raw] == f32(native):
                    reason = "binary32"
            counts[reason] += 1
    assert sum(counts.values()) == replay["failed_checks"]
    print(dict(counts), "strict differences retained", replay["failed_checks"])
    return replay["failed_checks"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("--spin-ax", type=Path, help="Check the public example against the range controls.")
    args = parser.parse_args()
    sys.exit(int(bool(audit(args.replay, probe(args.capture, args.spin_ax)))))
