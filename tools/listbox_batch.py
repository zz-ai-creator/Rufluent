"""Rescore saved Listbox runs together. Never executes a CLI, host, or scorer script.

Repeat --recheck default WEB NATIVE or --recheck controlled WEB NATIVE.
Legacy traces have no capture-time integrity receipt. Report their provenance
separately, even if an external SHA-256 inventory covers some of the files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from PIL import Image

import listboxes
from listboxes import compare, plan, read
from visual_archive import checked, identity, require, unique, verify_run
from visual_matrix import digest


def save(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)


def same(actual, expected):
    # bool and int compare equal in Python. A changed JSON type is significant.
    return (json.dumps(actual, sort_keys=True, allow_nan=False)
            == json.dumps(expected, sort_keys=True, allow_nan=False))


def inventory(native, web, receipt, trace):
    keys = ("light-1", "light-2", "dark-1", "dark-2")
    files = {native / name for name in ("report.json", "matrix.json", trace)}
    if receipt:
        files.update(native / name for name in ("capture.json", "pairs.json"))
        if trace == "trace.json":
            files.add(native / "matrix.trace.json")
    for folder in (native, web):
        for key in keys:
            files.add(folder / f"{key}.json")
            files.update(folder / f"{key}-{i}.png" for i in range(len(listboxes.actions)))
    attempts = web / "frames/attempts.jsonl"
    if attempts.exists():
        files.add(attempts)
    for path in files:
        require(path.resolve(strict=True) == path and path.is_file(), f"Invalid evidence path {path}")
    return {p: digest(p) for p in sorted(files)}


def review(variant, web, native, pins, cache=None, seals=None, expected=None):
    require(variant in ("default", "controlled"), "Expected default or controlled")
    require(web.is_dir() and native.is_dir() and web != native, "Expected separate evidence directories")
    require((native / "report.json").is_file(), "Missing original report")
    receipt = (native / "capture.json").exists()
    trace = "trace.json" if receipt and variant == "controlled" else "matrix.trace.json"
    entry = "examples/listboxes/src/" + ("Controlled.rv" if variant == "controlled" else "App.rv")
    before = inventory(native, web, receipt, trace)
    fingerprint = hashlib.sha256(json.dumps(sorted((str(p), v) for p, v in before.items())).encode()).hexdigest()
    if expected is not None:
        require(fingerprint == expected, "Inputs changed since previous review")
    if web / "frames/attempts.jsonl" in pins:
        require(web / "frames/attempts.jsonl" in before, "Missing indexed sampling log")
    covered = pins.keys() & before.keys()
    for path in covered:
        require(pins[path] == before[path], f"Index mismatch for {path}")
    original = read(native / "report.json")
    require(re.fullmatch("[0-9a-f]{64}", original["cli"]), "Invalid CLI digest")
    profiles = list(plan(web, native))
    jobs = [dict(id=k, theme=t, scale=s, scenario=str(native / f"{k}.json"), motion="reduce")
            for k, t, s, _, _ in profiles]
    require(same(read(native / "matrix.json"), jobs), "Wrong matrix settings or scenario path")
    data = read(native / trace)
    require(data["ok"] is True, "Failed matrix")
    report = dict(cli=original["cli"], cases={}, issues=[])
    if receipt:
        capture = read(native / "capture.json")
        require(capture["package"] == "rufluent-listboxes", "Wrong package")
        require(("source" in capture) == (variant == "controlled"), "Wrong receipt variant")
        if "source" in capture:
            require(capture["source"]["path"].replace("\\", "/") == entry, "Wrong receipt entry")
        verify_run(native, capture, original)
        if trace == "trace.json":
            require(before[native / "matrix.trace.json"] == before[native / trace], "Alternate trace changed")
        for name, expected in capture["hashes"].items():
            require(before[native / name] == expected, f"Changed capture file {name}")
        report["reference"] = {k: before[web / f"{k}.json"] for k, *_ in profiles}
    else:
        require(not (native / "pairs.json").exists() and "reference" not in original,
                "Missing VisualMatrix receipt")
    attempts = web / "frames/attempts.jsonl"
    if attempts in before:
        rows = [json.loads(line, object_pairs_hook=unique) for line in attempts.read_bytes().splitlines()]
        expected = [(f"{key}-{i}.png", scale, state["hashes"])
                    for key, _, scale, states, _ in profiles for i, state in enumerate(states)]
        require([(row["sample"], row["scale"], row["hashes"]) for row in rows] == expected,
                "Browser sample log changed")
    pairs = []
    for (key, _, scale, states, commands), case in zip(profiles, data["cases"], strict=True):
        require(case["id"] == key and type(case["exitCode"]) is int and case["exitCode"] == 0, f"Wrong or failed case {key}")
        result = case["result"]
        identity(result, key, entry, "rust-view")
        require(same(read(native / f"{key}.json"), commands), f"Changed commands for {key}")
        for command, step in zip(commands, result["steps"], strict=True):
            require(step["ok"] is True and [step["action"]] == list(command), f"Wrong step for {key}")
        compare(key, scale, result["steps"], states, web, native, report, pairs, variant, cache)
    require(same(report, original), "Rescored report differs from the saved report")
    if receipt:
        require(same(pairs, read(native / "pairs.json")), "Changed image pairs or regions")
    require(inventory(native, web, receipt, trace) == before, "Files changed during review")
    summary = dict(exit=int(bool(report["issues"])), issues=len(report["issues"]), cliRecorded=original["cli"],
                   evidence="VisualMatrix" if receipt else "legacy-no-capture-receipt",
                   indexedNative=sum(p.parent == native for p in covered),
                   indexedWeb=sum(p.parent == web for p in covered),
                   attemptsChecked=attempts in before, reportSha256=before[native / "report.json"],
                   steps=sum(m["steps"] for m in report["cases"].values()), pairs=len(pairs),
                   regions=sum(len(p["regions"]) for p in pairs))
    if seals is not None:
        seals.append([variant, str(web), str(native), fingerprint])
    return summary, report, pairs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--replay", nargs=2, metavar=("MANIFEST", "SHA256"),
                        help="Repeat a saved batch with the same paths, pins and input hashes")
    inputs.add_argument("--recheck", action="append", nargs=3,
                        metavar=("VARIANT", "WEB", "NATIVE"))
    parser.add_argument("--pins", nargs=2, metavar=("INDEX", "SHA256"),
                        help="Check covered files against a trusted {root, sha256} index")
    args = parser.parse_args(argv)
    if args.replay:
        if args.pins:
            parser.error("The replay already specifies its index")
        try:
            saved = checked(Path(args.replay[0]), args.replay[1].lower())
            require(saved["version"] == 1 and isinstance(saved["groups"], list) and saved["groups"],
                    "Invalid replay manifest")
            args.pins = saved["pins"]
            require(args.pins is None or (isinstance(args.pins, list) and len(args.pins) == 2
                                         and all(isinstance(s, str) for s in args.pins)), "Invalid replay pins")
            for row in saved["groups"]:
                require(isinstance(row, list) and len(row) == 4 and all(isinstance(s, str) for s in row)
                        and re.fullmatch("[0-9a-f]{64}", row[3]), "Invalid replay group")
            args.recheck = [row[:3] for row in saved["groups"]]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.error(str(exc))
    root = Path.cwd() / "target/rust"
    if root.resolve() != root:
        parser.error("Unexpected output path")
    jobs = [(v, Path(w).resolve(), Path(n).resolve()) for v, w, n in args.recheck]
    if any(root.is_relative_to(path) for _, web, native in jobs for path in (web, native)):
        parser.error("Output cannot be inside an input directory")
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=root, prefix="listbox-review-")).resolve()
    require(folder.parent == root, "Unexpected output folder")
    print(folder, flush=True)
    pins = {}
    if args.pins:
        index, sha256 = args.pins
        try:
            content = checked(Path(index), sha256.lower())
            base = Path(content["root"]).resolve(strict=True)
            pins = {base / k: v for k, v in content["sha256"].items()}
            require(pins and all(path.is_relative_to(base) and ".." not in path.parts for path in pins),
                    "Invalid index")
        except (OSError, ValueError, KeyError, AttributeError, TypeError, RuntimeError) as exc:
            parser.error(str(exc))
    rows, pairs, seen = [], [], set()
    cache, seals = {}, []
    for i, (variant, web, native) in enumerate(jobs):
        row = dict(variant=variant, web=str(web), native=str(native), exit=2)
        rows.append(row)
        try:
            require(native not in seen, "Repeated native capture")
            seen.add(native)
            expected = saved["groups"][i][3] if args.replay else None
            stats, report, group = review(variant, web, native, pins, cache, seals, expected)
            save(folder / f"{i}-report.json", report)
            for pair in group:
                pair["id"] = f"{i}/" + pair["id"]
            pairs.extend(group)
            row.update(stats)
        except (OSError, AssertionError, AttributeError, IndexError, KeyError, RuntimeError,
                SyntaxError, TypeError, ValueError, OverflowError, Image.DecompressionBombError) as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        print(i, variant, row["exit"], row.get("error", native.name), flush=True)
    totals = {k: sum(row.get(k, 0) for row in rows) for k in ("steps", "pairs", "regions", "issues")}
    totals["uniquePixelComparisons"] = len(cache)
    totals["invalid"] = sum(row["exit"] == 2 for row in rows)
    code = max(row["exit"] for row in rows)
    totals["regionsIncludingViewports"] = totals["regions"] + totals["pairs"]
    if pins and not any(row.get("indexedNative") or row.get("indexedWeb") for row in rows):
        code = 2
        totals["indexError"] = "No indexed files covered any complete group"
    save(folder / "report.json", dict(groups=rows, totals=totals, exit=code, index=args.pins,
         limitations="Legacy runs lack capture-time receipts. CLI digests are read from the reports. "
                     "No renderer revision or current build is verified."))
    if code != 2:
        save(folder / "pairs.json", pairs)
        replay = folder / "replay.json"
        index = [str(Path(args.pins[0]).resolve()), args.pins[1]] if args.pins else None
        save(replay, dict(version=1, groups=seals, pins=index))
        print("Replay", replay, digest(replay), flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
