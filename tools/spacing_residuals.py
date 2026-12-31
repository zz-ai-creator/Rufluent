"""Locate all over-8 pixels in a saved spacing run. No pass/fail decisions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageChops

from helper_controls import shot_trees
from spacing_delta import inputs, mask, read, schema
from visual_matrix import digest


def partition(web, native, rows, button, scale):
    def rect(box):
        x, y, w, h = box
        if w <= 0 or h <= 0:
            raise ValueError("Expected a nonempty box")
        return tuple(round(v * scale) for v in (x, y, x + w, y + h))

    errors = mask(web, native)
    named = Image.new("L", errors.size)
    for row in rows:
        named.paste(255, rect(row["box"]))
    target = rect([button[k] for k in ("x", "y", "width", "height")])
    if not (0 <= target[0] < target[2] <= web.width and 0 <= target[1] < target[3] <= web.height):
        raise ValueError("Incomplete Next button")
    inside = ImageChops.darker(named, errors)
    total = errors.histogram()[255]
    controls = inside.histogram()[255]
    switch = errors.crop(target)
    both = inside.crop(target).histogram()[255]
    next_only = switch.histogram()[255] - both
    counts = dict(named_only=controls - both, next_only=next_only, overlap=both,
                  outside=total - controls - next_only)
    # A repeated signature means the same positions and RGB pairs relative
    # to the button. Keep absolute bounds and count every original point.
    signature = sha256(str(switch.size).encode())
    signature.update(switch.tobytes())
    for image in (web, native):
        pixels = Image.new("RGB", switch.size)
        pixels.paste(image.crop(target).convert("RGB"), mask=switch)
        signature.update(pixels.tobytes())
    return dict(over8=total, counts=counts, next_bounds=target, next_signature=signature.hexdigest())


def residuals(reference, root, extra_modes=()):
    root = root.resolve()
    modes, names = schema(reference, extra_modes)
    saved = inputs(root, reference, modes, names)
    frames, records = {}, {}
    totals = Counter()
    for case in read(root / "trace.json")["cases"]:
        key = case["id"]
        trees = shot_trees(read(root / (key + ".json")), case["result"]["steps"])
        path = reference / (key + ".json")
        records[key] = digest(path)
        for state in read(path)["states"]:
            name = f"{key}-{state['mode']}.png"
            button, = (n["bounds"] for n in trees[name] if n["role"] == "Button" and n["label"] == "Next")
            with Image.open(reference / name) as web, Image.open(root / name) as native:
                frame = partition(web, native, state["rows"], button, int(key[-1]))
            frames[name] = dict(reference=digest(reference / name), **frame)
            totals.update(frame["counts"])
    return dict(diagnostic_only=True, run=saved, records=records, frames=frames, totals=dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--extra-mode", action="append", default=[])
    args = parser.parse_args()
    print(json.dumps(residuals(args.reference, args.root, args.extra_mode), indent=2))
