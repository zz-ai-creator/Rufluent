"""Partition default search symbol differences without modifying the original score."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops

from editor_content_reference import SIZES, verify
from theme_regions import exact_pixels
from visual_matrix import digest


def inspect(reference, native):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(reference)
    hashes = json.loads((native / "capture.json").read_bytes())["hashes"]
    report = json.loads((native / "report.json").read_bytes())
    counts = Counter()
    masks = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            states = json.loads((reference / (key + ".json")).read_bytes())["states"]
            for state in states:
                name = key + "-" + state["mode"] + ".png"
                assert hashes[name] == digest(native / name)
                with Image.open(reference / name) as web, Image.open(native / name) as host:
                    assert web.size == host.size
                    a, b = web.convert("RGB"), host.convert("RGB")
                for size in SIZES:
                    target = size + "-search"
                    row, = [row for row in state["rows"] if row["name"] == target]
                    x, y, w, h = row["before"]["box"]
                    assert w == h and w == dict(small=16, medium=20, large=24)[size]
                    box = tuple(round(v * scale) for v in (x, y, x+w, y+h))
                    left, right = a.crop(box), b.crop(box)
                    red, green, blue = ImageChops.difference(left, right).split()
                    diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
                    values, failed = exact_pixels(diff, 1, (0, 0, *diff.size))
                    label = target + "/before"
                    assert values == report["cases"][key][name]["exact"][label]
                    if failed:
                        counts[(name[:-4], label, "pixels", values[0])] += 1
                    points = [[i % diff.width, i // diff.width, v]
                              for i, v in enumerate(diff.tobytes()) if v > 8]
                    signature = (hashlib.sha256(left.tobytes()).hexdigest(),
                                 hashlib.sha256(right.tobytes()).hexdigest())
                    group = masks.setdefault(key + "-" + size, {})
                    group.setdefault(signature, dict(frames=[], points=points,
                                                     values=values))["frames"].append(name)
    original = Counter(tuple(i) for i in report["issues"]
                       if i[1] in {s + "-search/before" for s in SIZES} and i[2] == "pixels")
    assert counts == original
    return dict(failed=sum(counts.values()), report=digest(native / "report.json"),
                groups={k: [dict(web=a, host=b, **data) for (a, b), data in group.items()]
                        for k, group in masks.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    print(json.dumps(inspect(**vars(parser.parse_args())), indent=2))
