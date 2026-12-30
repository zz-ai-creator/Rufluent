"""Compare unchanged native PNGs to ordinary and full-raster Chrome captures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from avatar_cold import compare, frame, rect


def regions(state, scale):
    def bounds(box, pad):
        x, y, w, h = rect(box)
        return tuple(round(n * scale) for n in (x - pad, y - pad, x + w + pad, y + h + pad))

    yield "viewport", None
    if "groups" in state:
        for group in state["groups"]:
            yield group["name"], bounds(group["box"], 3)
            for item in group["items"]:
                yield group["name"] + "/" + item["name"], bounds(item["avatar"], 3)
    else:
        for name in ["fui-SwatchPicker", "fui-ColorSwatch"]:
            for i, box in enumerate(b for b in state["boxes"] if b["cls"] == name):
                yield f"{i}-{name}", bounds(box, 0)


PROFILES = ("light-1", "light-2", "dark-1", "dark-2")
ERRORS = (OSError, KeyError, TypeError, AttributeError, IndexError, ValueError)


def read_probe(folder, key, ordinary):
    probe = json.loads((folder / f"{key}.json").read_bytes())
    if (probe.get("probe") not in ("disable-partial-raster", "restore-frame") or "probe" in ordinary
            or probe["version"] != ordinary["version"]
            or ordinary.get("browser", probe["browser"]) != probe["browser"]):
        raise ValueError("Expected matching reference and raster diagnostic")
    if len(probe["states"]) != len(ordinary["states"]):
        raise ValueError(f"Unexpected frame count for {key}")
    return probe


def attempts(folder):
    results = {}
    for record in map(json.loads, (folder / "frames/attempts.jsonl").read_bytes().splitlines()):
        if record["sample"] in results:
            raise ValueError("Repeated diagnostic capture")
        results[record["sample"]] = record["hashes"]
    return results


def region_image(image, box):
    return image if box is None else image.crop(box)


def measure_group(reference, native, probes, key, case, prior_hashes):
    """Decode each ordinary/native frame once and keep only this frame in memory."""
    ordinary = json.loads((reference / f"{key}.json").read_bytes())
    controls = {path: read_probe(path, key, ordinary) for path in probes}
    for path, control in controls.items():
        if control["probe"] == "restore-frame" and path not in prior_hashes:
            prior_hashes[path] = attempts(path)
    results = {path: [] for path in controls}
    if not ordinary["states"]:
        raise ValueError(f"Missing states for {key}")
    for i, (before, recorded) in enumerate(zip(ordinary["states"], case["frames"], strict=True)):
        shot = f"{key}-{i}.png"
        a = frame(reference / shot, before.pop("hashes"))
        original = frame(native / shot)
        baseline = {}
        for label, box in regions(before, int(key[-1])):
            target = region_image(original, box)
            old = compare(region_image(a, box), target)
            if recorded[label] != [old["over8"], old["peak"]]:
                raise ValueError(f"Cannot reproduce original metric for {shot} {label}")
            baseline[label] = box, old, target.width * target.height * .01
        if set(baseline) != set(recorded):
            raise ValueError(f"Unexpected regions in {shot}")
        for path, control in controls.items():
            after = control["states"][i]
            b = frame(path / shot, after.pop("hashes"))
            if before != after:
                raise ValueError(f"Action, layout, state or accessibility changed in {path / shot}")
            prior = None
            if control["probe"] == "restore-frame" and control.get("restoreAt") in (None, i):
                name = f"{key}-{i}.before.png"
                prior = frame(path / name, prior_hashes[path][name])
            stats = {}
            for label, (box, old, limit) in baseline.items():
                target = region_image(original, box)
                new = compare(region_image(b, box), target)
                stats[label] = dict(ordinary=old, full=new, limit=limit)
                if prior is not None:
                    stats[label]["beforeRestore"] = compare(region_image(prior, box), target)
            row = dict(diff=compare(a, b), regions=stats)
            if prior is not None:
                row["samePageChange"] = compare(prior, b)
            results[path].append(row)
    return results


def measure(args, key, case):
    return measure_group(args.reference, args.native, [args.probe], key, case, {})[args.probe]


def batch(groups):
    output = Path(tempfile.mkdtemp(dir="target/rust", prefix="raster-batch-")).resolve()
    print(output, flush=True)
    pairs = {}
    for index, (reference, native, probe) in enumerate(groups, 1):
        pair = pairs.setdefault((reference.resolve(), native.resolve()), {})
        pair.setdefault(probe.resolve(), []).append(index)
    report = dict(groups=[], status=0)
    for (reference, native), probes in pairs.items():
        entry = dict(reference=str(reference), native=str(native), probes=[])
        report["groups"].append(entry)
        try:
            raw = (native / "report.json").read_bytes()
            entry["reportSha256"] = hashlib.sha256(raw).hexdigest()
            cases = json.loads(raw)["cases"]
            prior_hashes = {}
            data = {path: {} for path in probes}
            for key in PROFILES:
                for path, rows in measure_group(reference, native, probes, key, cases[key], prior_hashes).items():
                    data[path][key] = rows
            for path, profiles in data.items():
                rows = [row for frames in profiles.values() for row in frames]
                stats = [v for row in rows for v in row["regions"].values()]
                ordinary, diagnostic = [sum(v[mode]["over8"] > v["limit"] for v in stats)
                                        for mode in ("ordinary", "full")]
                entry.update(frames=len(rows), regions=len(stats), ordinary=ordinary)
                encoded = json.dumps(profiles, indent=2).replace("\n", os.linesep).encode("utf8")
                for i in probes[path]:
                    (output / f"{i}.json").write_bytes(encoded)
                entry["probes"].append(dict(path=str(path), indices=probes[path], diagnostic=diagnostic,
                                            sha256=hashlib.sha256(encoded).hexdigest()))
            print(native.name, entry["frames"], entry["regions"], "ordinary", entry["ordinary"],
                  "diagnostics", [v["diagnostic"] for v in entry["probes"]])
            report["status"] = max(report["status"], int(bool(entry["ordinary"])))
        except ERRORS as err:
            report["status"] = 2
            entry["error"] = f"{type(err).__name__}: {err}"
            print(native.name, entry["error"], file=sys.stderr)
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report["status"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", action="append", nargs=3, type=Path,
                        metavar=("REFERENCE", "NATIVE", "PROBE"),
                        help="Repeat to share source frames. Exits 1 on ordinary differences, 2 on invalid input.")
    parser.add_argument("paths", type=Path, nargs="*", metavar="PATH")
    args = parser.parse_args()
    if args.group and not args.paths:
        return batch(args.group)
    if args.group or len(args.paths) != 3:
        parser.error("Supply REFERENCE NATIVE PROBE or repeated --group REFERENCE NATIVE PROBE")
    args.reference, args.native, args.probe = args.paths
    cases = json.loads((args.native / "report.json").read_bytes())["cases"]
    data = {}
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        rows = measure(args, key, cases[key])
        stats = [v for row in rows for v in row["regions"].values()]
        counts = [sum(v[mode]["over8"] > v["limit"] for v in stats)
                  for mode in ("ordinary", "full")]
        print(key, len(rows), len(stats), sum(r["diff"]["peak"] > 0 for r in rows), *counts)
        paired = [r for r in rows if "samePageChange" in r]
        if paired:
            print("  same-page changed frames and prior failures",
                  sum(r["samePageChange"]["peak"] > 0 for r in paired),
                  sum(v["beforeRestore"]["over8"] > v["limit"] for v in stats if "beforeRestore" in v))
        data[key] = rows
    (args.probe / "diagnostic.json").write_text(json.dumps(data, indent=2), encoding="utf8")


if __name__ == "__main__":
    raise SystemExit(main())
