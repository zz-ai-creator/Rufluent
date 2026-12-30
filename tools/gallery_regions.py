"""Attach browser-recorded CSS rectangles to a gallery pixel manifest, without rendering."""
import argparse
import math
import re
from collections import Counter
from pathlib import Path
import json

from PIL import Image

from gallery_pixels import read, sha, stable


def rectangles(value, path="", label=""):
    if isinstance(value, list):
        for i, child in enumerate(value):
            yield from rectangles(child, f"{path}/{i}", label)
    elif isinstance(value, dict):
        hint = value.get("label") or value.get("name")
        if isinstance(hint, str) and hint.strip():
            label = " ".join(hint.split())[:64]
        if {"x", "y", "width", "height"} <= value.keys():
            yield path, label, [value[k] for k in ("x", "y", "width", "height")]
        elif isinstance(value.get("bounds"), list):
            yield path + "/bounds", label, value["bounds"]
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                token = key.replace("~", "~0").replace("/", "~1")
                yield from rectangles(child, f"{path}/{token}", label)


def recorded_state(ref):
    filename, _, pointer = ref.rpartition("#")
    obj = read(Path(filename))
    for part in pointer.split("/")[1:-1]:
        key = part.replace("~1", "/").replace("~0", "~")
        obj = obj[int(key)] if isinstance(obj, list) else obj[key]
    return obj


def collect(state, width, height, scale):
    zones, skipped = [], Counter()
    for key, label, box in rectangles(state):
        if len(box) != 4 or any(type(v) not in (float, int) or not math.isfinite(v) for v in box):
            raise ValueError(f"Invalid DOM rectangle at {key}")
        x, y, w, h = box
        if w < 0 or h < 0:
            raise ValueError(f"Negative dimension at {key}")
        left, top, right, bottom = (round(i * scale) for i in (x, y, x + w, y + h))
        if left >= right or top >= bottom:
            skipped["empty"] += 1
        elif max(left, 0) >= min(right, width) or max(top, 0) >= min(bottom, height):
            skipped["outside"] += 1
        else:
            zones.append({"name": (key or "/") + (" · " + label if label else ""), "box": box})
    return zones, skipped


def annotate(pairs):
    images = {Path(row["web"]).resolve() for row in pairs}
    stats = Counter()
    for row in pairs:
        if row.get("regions"):
            stats["preserved"] += 1
            continue
        web = Path(row["web"]).resolve()
        stable(row, web, sha(web))
        prefix = re.match(r"^(light|dark)-([12])(?=[.-])", web.name)
        if not prefix or "state" not in row:
            raise ValueError(f"Expected a light/dark profile and recorded state for {web}")
        scale = int(prefix[2])
        mate = web.with_name(f"{prefix[1]}-{3-scale}" + web.name[prefix.end():])
        if mate not in images or row.get("scale", scale) != scale:
            raise ValueError(f"Missing counterpart or conflicting scale for {web}")
        with Image.open(web) as frame, Image.open(mate) as other:
            if any(a * (3-scale) != b * scale for a, b in zip(frame.size, other.size)):
                raise ValueError(f"Scale dimensions disagree for {web}")
            zones, skipped = collect(recorded_state(row["state"]), *frame.size, scale)
        row.update(scale=scale, regions=zones)
        stats.update(skipped)
        stats["annotated" if zones else "noVisibleBoxes"] += 1
        stats["addedRegions"] += len(zones)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    items = read(args.pairs)
    stats = annotate(items)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(items, file, ensure_ascii=False, indent=1)
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
