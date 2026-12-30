"""Audit saved VisualMatrix evidence without invoking any historical binary.

Folders resolve relative to the manifest. Counts describe archived reports, not
unique components or the current checkout. Pixel comparison uses the emitted
pairs.json separately. The receipt pins a renderer path, not a renderer version.
"""
import argparse
from functools import lru_cache
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re
import tempfile

from PIL import Image

import gallery_pixels


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    obj = dict(items)
    require(len(items) == len(obj), "Duplicate JSON key")
    return obj


def checked(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, f"Changed {path.name}")
    return json.loads(raw, object_pairs_hook=unique)


def image_info(path):
    raw = path.read_bytes()
    with Image.open(BytesIO(raw)) as image:
        require(image.format == "PNG", f"Not a PNG: {path}")
        size = image.size
        image.verify()
    return hashlib.sha256(raw).hexdigest(), size


def verify_pairs(folder, package, pairs, shots, hashes, image):
    require(isinstance(pairs, list) and len(pairs) == len(shots), "Missing or extra image pairs")
    names = set()
    regions = 0
    for pair in pairs:
        name = pair["id"]
        require(name.startswith(package + "/") and name not in names, f"Invalid pair id {name}")
        names.add(name)
        native, web = Path(pair["native"]), Path(pair["web"])
        require(web.resolve() != native.resolve(), f"Web and native paths coincide for {name}")
        require(native.parent == folder and native.name in shots, f"Unexpected image {native}")
        require(type(pair["scale"]) in (int, float) and pair["scale"] == shots.pop(native.name),
                f"Wrong scale for {name}")
        digest, size = image(native)
        require(digest == hashes[native.name], f"Changed {native.name}")
        web_hash, web_size = image(web)
        require(size == web_size, f"Frame sizes differ for {name}")
        gallery_pixels.stable(pair, web, web_hash)
        labels = set()
        for area in pair["regions"]:
            label = area["name"]
            require(label.strip() and label not in labels, f"Invalid region name in {name}")
            labels.add(label)
            x, y, w, h = area["box"]
            require(all(map(math.isfinite, (x, y, w, h))) and min(w, h) > 0, f"Bad area in {name}")
        regions += len(labels)
    return regions


def identity(data, key, entry, execution):
    require(data["ok"] is True and data["engine"] == "native" and data["backend"] == "ruvis"
            and data["behavior"] == "rust" and data["requiresVm"] is False
            and data["execution"] == execution, f"Unexpected host for {key}")
    actual = data["entry"].replace("\\", "/")
    require(actual == entry or actual.endswith("/" + entry), f"Wrong entry for {key}")


def verify_run(folder, capture, report):
    require(isinstance(report["cases"], dict) and report["cases"], "Missing report cases")
    hashes = capture["hashes"]
    package = capture["package"]
    require(re.fullmatch(r"rufluent-[a-z0-9-]+", package), "Invalid package")
    require(re.fullmatch(r"[0-9a-f]{64}", capture["cli"]) and capture["cli"] == report["cli"],
            "CLI identity mismatch")
    require(isinstance(capture["renderer"], str) and capture["renderer"].strip(), "Missing renderer")
    entry = "examples/" + package.removeprefix("rufluent-") + "/src/App.rv"
    trace_name = "matrix.trace.json"
    if "source" in capture:
        source = capture["source"]
        require(re.fullmatch(r"[0-9a-f]{64}", source["sha256"]), "Invalid source hash")
        entry = source["path"].replace("\\", "/")
        require(entry.startswith("examples/" + package.removeprefix("rufluent-") + "/")
                and ".." not in entry.split("/"), "Wrong example source")
        trace_name = "trace.json"
    execution = "static-rust" if capture.get("release") else "rust-view"
    jobs = checked(folder / "matrix.json", hashes["matrix.json"])
    trace = checked(folder / trace_name, hashes[trace_name])
    require(trace["ok"] is True and jobs, "Empty or failed matrix")
    # Interaction examples record the live tree before each screenshot, including
    # the focus-induced layout change that a standalone tree cannot show.
    live_buttons = entry in {"examples/menu-buttons/src/Availability.rv", "examples/menu-buttons/src/Activation.rv"}
    ids, shots = [], {}
    for job, case in zip(jobs, trace["cases"], strict=True):
        key = job["id"]
        require(key and key not in ids and key == case["id"], f"Duplicate or misordered case {key}")
        ids.append(key)
        file = Path(job["scenario"])
        require(file.parent == folder and file.name == key + ".json", f"Invalid scenario path for {key}")
        require(job["theme"] in ("light", "dark") and type(job["scale"]) in (int, float)
                and job["scale"] > 0, f"Invalid theme or scale for {key}")
        actions = checked(file, hashes[file.name])
        data = case["result"]
        require(case["exitCode"] == 0 and data["ok"] is True and actions, f"Failed case {key}")
        identity(data, key, entry, execution)
        for i, (step, action) in enumerate(zip(data["steps"], actions, strict=True)):
            require(step["ok"] is True and list(action) == [step["action"]], f"Wrong step {key}/{i}")
            if "screenshot" in action:
                if live_buttons:
                    tree = data["steps"][i-1] if i else {}
                    require(tree.get("action") == "tree" and tree.get("scale") == job["scale"]
                            and tree.get("elements"), f"Missing menu button tree for {key}/{i}")
                shot = Path(action["screenshot"])
                require(shot.parent == folder and shot.suffix == ".png" and shot.name not in shots,
                        f"Invalid or repeated screenshot {shot}")
                shots[shot.name] = job["scale"]
        row = report["cases"].get(key)
        if isinstance(row, dict) and "steps" in row:
            require(row["steps"] == len(actions), f"Report step count changed for {key}")
    expected = {"matrix.json", trace_name, *(key + ".json" for key in ids), *shots}
    # Compound buttons also captured semantic trees and two standalone tests.
    attachments = {}
    split_app = package == "rufluent-split-buttons" and entry not in {
        "examples/split-buttons/src/Direction.rv", "examples/split-buttons/src/Wrapping.rv",
        "examples/split-buttons/src/MessageActions.rv",
    }
    icon_app = package == "rufluent-button-icons" and entry != "examples/button-icons/src/Direction.rv"
    if icon_app or (package == "rufluent-menu-buttons" and not live_buttons) or split_app:
        attachments.update({j["id"] + ".tree.json": (entry, j["scale"]) for j in jobs})
    if split_app:
        names = "examples/split-buttons/src/Names.rv"
        attachments.update({"names.tree.json": (names, 1), "names.trace.json": (names, 10),
                            "test.trace.json": (entry, 15)})
    require((expected | attachments.keys()) == hashes.keys(), "Receipt file inventory differs")
    for name, (source, count) in attachments.items():
        data = checked(folder / name, hashes[name])
        identity(data, name, source, execution)
        if name.endswith(".tree.json"):
            require(data["scale"] == count and data["elements"], f"Incomplete tree {name}")
        else:
            require(len(data["steps"]) == count and all(s["ok"] is True for s in data["steps"]),
                    f"Failed auxiliary trace {name}")
    # Image states and the original tooltip interaction sequence each
    # have one report row per screenshot. Direction.rv groups by job.
    per_frame = package == "rufluent-images" or entry == "examples/tooltips/src/App.rv"
    samples = [Path(name).stem for name in shots] if per_frame else ids
    require(list(report["cases"]) == samples, "Report case inventory differs")
    final = report.get("finalDom", {})
    require(type(final.get("unavailable", 0)) is int and final.get("unavailable", 0) >= 0,
            "Invalid final DOM availability")
    if final:
        require(list(final["cases"]) == samples, "Final DOM case inventory differs")
    if entry == "examples/comboboxes/tests/CompositionPrevent.rv":
        require("nativeIssues" in report, "Missing native contract results")
    native = report.get("nativeIssues", [])
    for issues in (report["issues"], native, final.get("issues", [])):
        require(isinstance(issues, list) and all(isinstance(i, list) and i and i[0] in report["cases"] for i in issues),
                "Invalid report issue")
    steps = sum(len(c["result"]["steps"]) for c in trace["cases"])
    return shots, dict(package=package, cli=capture["cli"], renderer=capture["renderer"],
                       source=capture.get("source"), execution=execution, jobs=len(jobs), steps=steps,
                       cases=len(samples), issues=len(report["issues"]), nativeIssues=len(native),
                       finalIssues=len(final.get("issues", [])),
                       unavailable=final.get("unavailable", 0))


def audit(manifest: Path):
    """Return the integrity summary and original image pairs with namespaced IDs."""
    groups, invalid, pairs = {}, {}, []
    seen, pair_ids = set(), set()
    image = lru_cache(maxsize=None)(image_info)
    # An earlier audit in the same interpreter must not hide a changed browser log.
    gallery_pixels.read.cache_clear()
    gallery_pixels.attempts.cache_clear()
    errors = (OSError, KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError,
              SyntaxError, Image.DecompressionBombError)
    try:
        entries = json.loads(manifest.read_bytes(), object_pairs_hook=unique)["groups"]
        require(isinstance(entries, dict) and entries, "Expected non-empty groups")
    except errors as exc:
        entries = {}
        invalid["manifest"] = str(exc)
    for name, spec in entries.items():
        try:
            require(name.strip(), "Empty group name")
            folder = (manifest.parent / spec["folder"]).resolve()
            require(folder not in seen, "Repeated archive folder")
            capture, report, items = (checked(folder / (k + ".json"), spec[k])
                                      for k in ("capture", "report", "pairs"))
            shots, stats = verify_run(folder, capture, report)
            regions = verify_pairs(folder, capture["package"], items, shots, capture["hashes"], image)
            for item in items:
                item["id"] = name + "/" + item["id"]
                require(item["id"] not in pair_ids, f"Duplicate qualified pair: {item['id']}")
            stats.update(pairs=len(items), regions=regions)
            groups[name] = stats
            seen.add(folder)
            pairs.extend(items)
            pair_ids.update(item["id"] for item in items)
        except errors as exc:
            invalid[name] = f"{type(exc).__name__}: {exc}"
    image.cache_clear()
    gallery_pixels.read.cache_clear()
    gallery_pixels.attempts.cache_clear()
    failures = ("issues", "nativeIssues", "finalIssues", "unavailable")
    fields = ("jobs", "steps", "cases", "pairs", "regions", *failures)
    totals = {field: sum(stats[field] for stats in groups.values()) for field in fields}
    failed = sum(any(g[k] for k in failures) for g in groups.values())
    totals.update(groups=len(entries), valid=len(groups), invalid=len(invalid), failed=failed,
                  passed=len(groups) - failed, zeroPairs=sum(not g["pairs"] for g in groups.values()),
                  packages=len({g["package"] for g in groups.values()}))
    return dict(groups=groups, invalid=invalid, totals=totals, exit=2 if invalid else int(bool(failed))), pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--pixels", action="store_true", help="Run the browser comparison on all verified pairs")
    args = parser.parse_args()
    output = Path("target/rust")
    output.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=output, prefix="archive-"))
    print(out.resolve(), flush=True)
    report, pairs = audit(args.manifest)
    if args.pixels and pairs:
        folder = out / "pixels"
        folder.mkdir()
        summary = gallery_pixels.run(pairs, folder, False)
        report["pixelSummary"] = summary
        report["exit"] = max(report["exit"], 2 if summary["invalid"] else int(bool(summary["flagged"])))
    for name, obj in (("report", report), ("pairs", pairs)):
        with (out / (name + ".json")).open("x", encoding="utf-8") as stream:
            json.dump(obj, stream, indent=2, ensure_ascii=False)
    print(report["totals"])
    return report["exit"]


if __name__ == "__main__":
    raise SystemExit(main())
