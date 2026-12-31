"""Audit editor pixel failures against the same theme and direction at rest."""
import argparse
from collections import Counter
import json
from pathlib import Path

from PIL import Image, ImageChops

from editor_content import pixel_parts
from editor_content_reference import SIZES, verify
from gallery_pixels import regions
from theme_regions import exact_pixels
from visual_matrix import digest


def difference(a, b):
    red, green, blue = ImageChops.difference(a, b).split()
    return ImageChops.lighter(red, ImageChops.lighter(green, blue))


def color_count(image):
    red, green, blue = image.split()
    high = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    low = ImageChops.darker(red, ImageChops.darker(green, blue))
    return sum(ImageChops.subtract(high, low).histogram()[4:])


def compare_rest(images, neutral, box):
    web, host = [im.crop(box) for im in images]
    previous, native = [im.crop(box) for im in neutral]
    return dict(webColor=[color_count(previous), color_count(web)],
                hostColor=[color_count(native), color_count(host)],
                webChanges=sum(difference(previous, web).histogram()[9:]),
                hostChanges=sum(difference(native, host).histogram()[9:]),
                restOver8=sum(difference(previous, native).histogram()[9:]))


def audit_frame(images, neutral, scale, state, metrics, frame):
    diff = difference(*images)
    rows = state["rows"]
    zones = [dict(name=r["name"], box=r["box"]) for r in rows]
    zones.extend(dict(name=r["name"] + "/input", box=r["input"]["box"]) for r in rows)
    zones.extend(pixel_parts(rows))
    viewport = dict(name="viewport", box=[0, 0, diff.width / scale, diff.height / scale])
    expanded = regions(dict(regions=[viewport, *zones], scale=scale), diff)
    if expanded != metrics["expanded"]:
        raise ValueError(f"Expanded score changed in {frame}")
    scores, failures = {}, []
    for zone in zones:
        key = zone["name"]
        scores[key], failed = exact_pixels(diff, scale, zone["box"])
        if failed:
            x, y, w, h = zone["box"]
            box = [round(v * scale) for v in (x, y, x + w, y + h)]
            failures.append(([frame, key, "pixels", scores[key][0]], box))
    if scores != metrics["exact"]:
        raise ValueError(f"Exact score changed in {frame}")
    for area in expanded:
        if area["flagged"]:
            failures.append(([frame, area["name"], "expanded", area["over8"], area["flatPeak"]],
                             area["bounds"]))
    records = []
    coverage = Image.new("L", diff.size)
    focus = {row["name"] for row in rows if row["focused"]}
    for issue, box in failures:
        coverage.paste(255, tuple(box))
        row = issue[1].split("/")[0]
        item = dict(issue=issue, box=box)
        if neutral and row not in focus and row != "viewport":
            item["neutral"] = compare_rest(images, neutral, box)
        records.append(item)
    unique = sum(ImageChops.darker(coverage, diff).histogram()[9:])
    return records, dict(uniqueOver8=unique, fullOver8=expanded[0]["over8"],
                         summedOver8=sum(issue[3] for issue, _ in failures))


def inspect(reference, native):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report = json.loads((native / "report.json").read_bytes())
    hashes = json.loads((native / "capture.json").read_bytes())["hashes"]
    if report["reference"] != verify(reference):
        raise ValueError("Changed reference")
    records, counts = [], {}
    for key in ("light-1", "light-2", "dark-1", "dark-2"):
        scale = int(key[-1])
        states = json.loads((reference / (key + ".json")).read_bytes())["states"]
        for state in states:
            mode = state["mode"]
            frame = key + "-" + mode
            name = frame + ".png"
            if digest(native / name) != hashes[name]:
                raise ValueError(f"Changed native image {name}")
            images = []
            for root in (reference, native):
                with Image.open(root / name) as im:
                    assert im.size == (840 * scale, 432 * scale)
                    images.append(im.convert("RGB"))
            size, _, rest = mode.partition("-")
            if size in SIZES:
                assert baseline["mode"] == rest
                def other(rows):
                    return [r for r in rows if r["name"] != size + "-customSearch"]
                assert other(state["rows"]) == other(baseline["rows"])
                neutral = previous
            else:
                previous, baseline, neutral = images, state, None
            items, counts[frame] = audit_frame(images, neutral, scale, state,
                                               report["cases"][key][name], frame)
            records.extend(items)
    scored = [i for i in report["issues"] if len(i) > 2 and i[2] in ("pixels", "expanded")]
    if Counter(tuple(r["issue"]) for r in records) != Counter(map(tuple, scored)):
        raise ValueError("Recomputed failures differ from strict report")
    return dict(report=digest(native / "report.json"), frames=counts, failures=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    print(json.dumps(inspect(**vars(parser.parse_args())), indent=2))
