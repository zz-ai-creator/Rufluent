"""Rank full-frame pixel differences, retaining incomparable inputs and original images."""
import argparse
import csv
from functools import lru_cache
from io import BytesIO
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=8)
def read(path):
    return json.loads(path.read_bytes())


@lru_cache(maxsize=8)
def attempts(path):
    records = {}
    for line in path.read_bytes().splitlines():
        row = json.loads(line)
        records.setdefault(row["sample"], []).append(row["hashes"])
    return records


def stable(pair, web, digest):
    """Check the recorded capture for this sample before computing any difference."""
    if "state" in pair:
        if not isinstance(pair["state"], str):
            raise ValueError("Expected a JSON reference")
        name, sep, pointer = pair["state"].rpartition("#")
        if not sep or not pointer.startswith("/"):
            raise ValueError("Expected a JSON reference such as light-1.json#/states/0/hashes")
        obj = read(Path(name))
        for part in pointer[1:].split("/"):
            if isinstance(obj, list) and not part.isdecimal():
                raise ValueError("Expected a non-negative list index")
            token = part.replace("~1", "/").replace("~0", "~")
            obj = obj[int(token)] if isinstance(obj, list) else obj[token]
        # Direction suites reference the complete state, including layout data.
        if isinstance(obj, dict):
            fields = obj.keys() & {"hashes", "frames"}
            if len(fields) != 1:
                raise ValueError("Expected one set of browser frame hashes")
            obj = obj[fields.pop()]
        hashes = obj
    else:
        log = Path(pair.get("attempts", web.parent / "frames" / "attempts.jsonl"))
        records = attempts(log).get(web.name, [])
        if len(records) != 1:
            raise ValueError(f"Expected one capture of {web.name} in {log}, found {len(records)}")
        hashes = records[0]
    if hashes != [digest] * 5:
        raise ValueError(f"Expected five equal samples matching {web.name}")


def desktop(previous, current):
    """Use the union of the two Gallery inventories. Never silently omit an unmatched page."""
    def inventory(folder):
        pages = {}
        for theme, entries in read(folder / "report.json").items():
            for label, digest in entries.items():
                name = f"{theme}-{label}.png"
                if Path(name).name != name or name in pages:
                    raise ValueError(f"Invalid Gallery page {name}")
                pages[name] = digest
        return pages

    a, b = inventory(previous), inventory(current)
    return [dict(id=n, web=str(previous / n), native=str(current / n), old=a.get(n), new=b.get(n))
            for n in sorted(a.keys() | b.keys())]


def add_desktop_regions(pairs, folders):
    """Use the union of visible old and new layout rectangles, in CSS pixels."""
    groups = {}
    for pair in pairs:
        key = "-".join(pair["id"].split("-", 2)[:2])
        if key not in ("light-1", "dark-1", "light-2", "dark-2"):
            raise ValueError(f"Unknown Gallery theme or scale: {key}")
        groups.setdefault(key, {})[pair["id"]] = pair
    for key, pages in groups.items():
        scale = int(key[-1])
        tables = [read(folder / f"{key}.regions.json") for folder in folders]
        if any(not isinstance(table, dict) or table.keys() != pages.keys() for table in tables):
            raise ValueError(f"Incomplete region inventory for {key}")
        for filename, pair in pages.items():
            boxes = {}
            for table, side in zip(tables, ("old", "new"), strict=True):
                frame = table[filename]
                if frame["sha256"] != pair[side] or not frame["nodes"]:
                    raise ValueError(f"Unmatched {side} regions for {filename}")
                seen = set()
                for index, node in enumerate(frame["nodes"]):
                    identity = node["id"]
                    if identity is None:
                        # Renderer-only shapes (e.g. a slider thumb) have no DOM identity.
                        # Give each a frame-local ordinal, keeping their rectangles in scope.
                        if not (node["type"] is None and node["template"] is None and
                                node["accessibilityHidden"] is True and node["role"] is None and
                                node["elementId"] is None and node["focused"] is False):
                            raise ValueError(f"Missing node identity in {filename}")
                        name = f"Paint shape @{index}"
                    elif type(identity) is not int or identity in seen:
                        raise ValueError(f"Invalid or duplicate node in {filename}")
                    else:
                        seen.add(identity)
                        name = f"{node['type']} #{identity}"
                    bounds = node["layoutBounds"]
                    if bounds is None:
                        continue
                    box = tuple(bounds[field] for field in ("x", "y", "width", "height"))
                    x, y, w, h = box
                    if not all(math.isfinite(v) for v in box) or min(w, h) < 0:
                        raise ValueError(f"Invalid bounds in {filename}")
                    if (max(0, round(x * scale)) >= min(880 * scale, round((x + w) * scale)) or
                            max(0, round(y * scale)) >= min(640 * scale, round((y + h) * scale))):
                        continue
                    boxes.setdefault((name, box), []).append(side)
            if not boxes:
                raise ValueError(f"No visible regions in {filename}")
            pair.update(scale=scale, regions=[
                dict(name=f"{name} ({'/'.join(sides)})", box=box)
                for (name, box), sides in boxes.items()
            ])


def check_viewport(diff, issues, *frame):
    """Apply the browser frame budget independently of all region budgets."""
    over = sum(diff.histogram()[9:])
    if over * 100 > diff.width * diff.height:
        issues.append([*frame, "viewport", over])
    return [over, diff.getextrema()[1]]


def regions(pair, diff, exact=False, identical=False):
    """Measure named CSS rectangles against one full-resolution difference map."""
    scale = pair.get("scale", 1)
    items = pair.get("regions", [])
    if not isinstance(items, list) or not isinstance(scale, (float, int)) or scale <= 0:
        raise ValueError("Expected a list of regions and a positive scale")
    seen, rows = set(), []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Expected a named region")
        name = item["name"]
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError("Expected unique non-empty region names")
        seen.add(name)
        x, y, width, height = item["box"]
        if width <= 0 or height <= 0:
            raise ValueError(f"Invalid area for {name}")
        left, top, right, bottom = (round(n * scale) for n in (x, y, x + width, y + height))
        if max(left, 0) >= min(right, diff.width) or max(top, 0) >= min(bottom, diff.height):
            raise ValueError(f"Region outside the screenshot: {name}")
        # The same padded rectangle selects pixels on both sides. Do not count
        # fabricated pixels beyond a viewport edge in the area denominator.
        box = [max(0, round((x - 4) * scale)), max(0, round((y - 4) * scale)),
               min(diff.width, round((x + width + 4) * scale)), min(diff.height, round((y + height + 4) * scale))]
        if exact and identical and not item.get("probes") and not item.get("marginProbes"):
            pixels = (box[2] - box[0]) * (box[3] - box[1])
            rows.append(dict(name=name, bounds=box, pixels=pixels, different=0, over8=0,
                             ratio=0.0, peak=0, flatPeak=None, flagged=False))
            continue
        crop = diff.crop(box)
        pixels = crop.width * crop.height
        hist = crop.histogram()
        over = sum(hist[9:])
        samples = []
        for a, b in item.get("probes", []):
            if not (x <= a < x + width and y <= b < y + height and
                    0 <= a * scale < diff.width and 0 <= b * scale < diff.height):
                raise ValueError(f"Flat color sample outside {name}")
            samples.append(diff.getpixel((int(a * scale), int(b * scale))))
        # A surrounding background sample must fall in the scored focus margin.
        # Never enlarge the crop to include a probe or relax the control check.
        for a, b in item.get("marginProbes", []):
            if (x <= a < x + width and y <= b < y + height or
                    not (box[0] <= a * scale < box[2] and box[1] <= b * scale < box[3])):
                raise ValueError(f"Invalid margin sample for {name}")
            samples.append(diff.getpixel((int(a * scale), int(b * scale))))
        peak = max(samples, default=None)
        rows.append(dict(name=name, bounds=box, pixels=pixels, different=pixels - hist[0], over8=over,
                         ratio=over / pixels, peak=crop.getextrema()[1], flatPeak=peak,
                         flagged=(hist[0] != pixels if exact else over * 100 > pixels or (peak is not None and peak > 1))))
    return rows


def frame_difference(web, native, hashes, out, index, is_gallery):
    """Return a single shared RGB difference map, retaining only this pair in memory."""
    data = web.read_bytes(), native.read_bytes()
    if tuple(hashlib.sha256(raw).hexdigest() for raw in data) != hashes:
        raise ValueError("Image changed while comparing")
    with Image.open(BytesIO(data[0])) as first, Image.open(BytesIO(data[1])) as second:
        if first.size != second.size:
            raise ValueError(f"Size mismatch {first.size} and {second.size}")
        if first.format != "PNG" or second.format != "PNG":
            raise ValueError("Expected PNG captures")
        w, h = first.size
        delta = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
    r, g, blue = delta.split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
    hist = diff.histogram()
    pixels = w * h
    different = pixels - hist[0]
    over = sum(hist[9:])
    # Native baselines use exact RGB equality. Browser samples use the full-frame
    # diagnostic in addition to the independent component checks.
    threshold = 0 if is_gallery else 8
    mask = bbox = None
    if different > 0 and (is_gallery or over > 0):
        alpha = diff.point([0 if v <= threshold else 255 for v in range(256)])
        bbox = alpha.getbbox()
        mask = f"mask/{index:06d}.png"
        alpha.putpalette([0, 0, 0] * 255 + [255, 0, 71])
        alpha.save(out / mask, transparency=0, compress_level=1)
    flagged = different > 0 if is_gallery else over * 100 > pixels
    return diff, dict(referenceSha256=hashes[0], nativeSha256=hashes[1], width=w, height=h,
                      pixels=pixels, different=different, over8=over, ratio=over / pixels,
                      peak=diff.getextrema()[1], bbox=bbox, mask=mask, frameFlagged=flagged)


def measure(item, web, native, is_gallery, diff, frame):
    if is_gallery and "scale" in item and diff.size != (880 * item["scale"], 640 * item["scale"]):
        raise ValueError("Unexpected Gallery viewport")
    zones = regions(item, diff, is_gallery, frame["different"] == 0)
    return dict(id=item["id"], reference=web.as_uri(), native=native.as_uri(),
                **frame, regions=zones, flagged=frame["frameFlagged"] or any(z["flagged"] for z in zones))


def safe(label):
    # Keep external labels from being read as spreadsheet formulas.
    return "'" + label if label.lstrip().startswith(("=", "+", "-", "@")) else label


def run(pairs, out, is_gallery):
    (out / "mask").mkdir()
    results, errors, ids, seen = [], [], set(), set()
    groups = {}
    failures = (KeyError, ValueError, IndexError, OSError, TypeError, SyntaxError, OverflowError,
                Image.DecompressionBombError)
    # Keep the evidence checks and regions of each occurrence, even across identical files.
    read.cache_clear()
    attempts.cache_clear()
    for index, item in enumerate(pairs):
        try:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"].strip():
                raise ValueError("Expected a named pair")
            if item["id"] in ids:
                raise ValueError(f"Duplicate ID {item['id']}")
            ids.add(item["id"])
            paths = Path(item["web"]).resolve(), Path(item["native"]).resolve()
            if paths in seen:
                raise ValueError("Duplicate path pair")
            seen.add(paths)
            web, native = paths
            if web == native:
                raise ValueError("Reference and native paths must differ")
            key = sha(web), sha(native)
            if is_gallery:
                if key != (item["old"], item["new"]):
                    raise ValueError("File missing from inventory or SHA256 changed")
            else:
                stable(item, web, key[0])
            groups.setdefault(key, []).append((index, item, web, native))
        except failures as error:
            errors.append(dict(index=index, item=item, reason=str(error)))
    for hashes, samples in groups.items():
        index, _, web, native = samples[0]
        try:
            diff, frame = frame_difference(web, native, hashes, out, index, is_gallery)
        except failures as error:
            errors.extend(dict(index=i, item=item, reason=str(error)) for i, item, _, _ in samples)
            continue
        for index, item, web, native in samples:
            try:
                results.append(measure(item, web, native, is_gallery, diff, frame))
            except failures as error:
                errors.append(dict(index=index, item=item, reason=str(error)))
        diff.close()
    errors.sort(key=lambda x: x["index"])
    if is_gallery:
        results.sort(key=lambda x: (-x["different"], x["id"]))
    else:
        results.sort(key=lambda x: (-x["ratio"], -x["different"], x["id"]))
    totals = {key: sum(row[key] for row in results) for key in ("pixels", "different", "over8", "flagged")}
    summary = dict(uniqueFramePairs=len(groups), mode="desktop" if is_gallery else "browser", inputs=len(pairs), compared=len(results),
                   invalid=len(errors), identical=sum(not row["different"] for row in results), **totals)
    zone_count = sum(len(f["regions"]) for f in results)
    if zone_count:
        summary.update(regions=zone_count, flaggedRegions=sum(z["flagged"] for f in results for z in f["regions"]),
                       flaggedFrames=sum(f["frameFlagged"] for f in results))
    report = dict(summary=summary, errors=errors, frames=results)
    (out / "pairs.json").write_text(json.dumps(pairs, indent=2), encoding="utf-8")
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if results:
        with (out / "frames.csv").open("w", encoding="utf-8-sig", newline="") as file:
            table = csv.DictWriter(file, fieldnames=[k for k in results[0] if k != "regions"], extrasaction="ignore")
            table.writeheader()
            for row in results:
                table.writerow(dict(row, id=safe(row["id"])))
    if zone_count:
        with (out / "regions.csv").open("w", encoding="utf-8-sig", newline="") as file:
            table = csv.writer(file)
            table.writerow(["id", "region", "bounds", "pixels", "different", "over8", "ratio", "peak", "flatPeak", "flagged"])
            for row in results:
                for zone in row["regions"]:
                    table.writerow([safe(row["id"]), safe(zone["name"]), zone["bounds"], zone["pixels"],
                                    zone["different"], zone["over8"], zone["ratio"], zone["peak"],
                                    zone["flatPeak"], zone["flagged"]])
    data = json.dumps(report, separators=(",", ":")).replace("<", "\\u003c")
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    (out / "index.html").write_text(page.replace("__REPORT__", data), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pairs", nargs="+", type=Path, help="JSON list of {id, web, native, [attempts or state], [scale], [regions]}")
    mode.add_argument("--match", nargs=2, type=Path, metavar=("WEB", "NATIVE"),
                      help="Compare identically named top-level PNGs, excluding *.diff.png")
    mode.add_argument("--desktop", nargs=2, type=Path, metavar=("PREVIOUS", "CURRENT"),
                      help="Verify two Gallery report.json directories with exact RGB equality")
    parser.add_argument("--regions", action="store_true", help="Use both Gallery node inventories")
    args = parser.parse_args()
    if args.regions and not args.desktop:
        parser.error("--regions requires --desktop")
    if args.pairs:
        try:
            pairs = []
            for path in args.pairs:
                group = read(path)
                if not isinstance(group, list) or not group:
                    parser.error(f"Expected at least one pair in {path}")
                pairs.extend(group)
        except (OSError, ValueError) as error:
            parser.error(str(error))
    elif args.match:
        web, native = args.match
        names = {p.name for folder in args.match for p in folder.glob("*.png") if not p.name.endswith(".diff.png")}
        pairs = [dict(id=n, web=str(web / n), native=str(native / n)) for n in sorted(names)]
    else:
        try:
            pairs = desktop(*args.desktop)
            if args.regions:
                add_desktop_regions(pairs, args.desktop)
        except (OSError, ValueError, AttributeError, KeyError, TypeError, OverflowError) as error:
            parser.error(str(error))
    if not isinstance(pairs, list) or not pairs:
        parser.error("No screenshot pairs")
    base = Path("target/rust")
    base.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="gallery-pixels-", dir=base)).resolve()
    print(out, flush=True)
    summary = run(pairs, out, args.desktop is not None)
    print(json.dumps(summary), flush=True)
    return 2 if summary["invalid"] else int(summary["flagged"] > 0)


if __name__ == "__main__":
    sys.exit(main())
