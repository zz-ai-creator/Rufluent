"""Diagnose failed Persona crops without changing any acceptance scores."""
from collections import Counter
import csv
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageStat

folder = ".local/persona-themes" if "--themes" in sys.argv else ".local/persona"
directory = Path(__file__).resolve().parents[1] / folder
with (directory / "scores.csv").open(encoding="utf-8") as f:
    failures = [r for r in csv.DictReader(f) if float(r["mae"]) >= 10]
cases = json.loads((directory / "tests.json").read_text(encoding="utf-8"))
counts = Counter()
residual = Counter()
colored = Counter()
coverage = []
previous = None
for row in failures:
    n = int(row["case"])
    if previous != n:
        slots = json.loads((directory / f"{n}.json").read_text(encoding="utf-8"))
        react, gray, native = [
            Image.open(directory / f"{prefix}{n}.png").convert("RGB")
            for prefix in ("", "gray-", "native-")
        ]
        previous = n
    key = row["slot"]
    x, y, w, h = next(slot[1:] for slot in slots[int(row["item"])] if slot[0] == key)
    box = (int(x), int(y), math.ceil(x+w), math.ceil(y+h))
    candidates = [(dx, dy, native.crop((box[0]+dx, box[1]+dy, box[2]+dx, box[3]+dy)))
                  for dx in (0, -1, 1) for dy in (0, -1, 1)]
    for name, image in [("RGB", react), ("gray", gray)]:
        target = image.crop(box)
        for label, sample in [(name, target), ("native", candidates[0][2])] if name == "RGB" else [(name, target)]:
            r, g, b = sample.split()
            if ImageChops.difference(r, g).getbbox() or ImageChops.difference(g, b).getbbox():
                colored[label] += 1
        scores = [(sum(ImageStat.Stat(ImageChops.difference(target, crop)).mean)/3, dx, dy)
                  for dx, dy, crop in candidates]
        expected = row["mae" if name == "RGB" else "grayscaleChrome"]
        if round(scores[0][0], 3) != float(expected):
            raise ValueError(f"Stale scores for case {n}, item {row['item']}, {key}. Replay Persona first.")
        best, dx, dy = min(scores, key=lambda v: v[0])
        if name == "gray" and best >= 10:
            native_crop = candidates[0][2]
            def ink(im):
                background = Image.new("RGB", im.size, im.getpixel((0, 0)))
                return ImageChops.difference(im, background).getbbox()
            def white_ink(im):
                # Only meaningful for white on black. Mean RGB intensity is a
                # coverage proxy, not a measurement of the renderer's alpha.
                return sum(ImageStat.Stat(im).sum) / (255 * 3)
            if cases[n].get("scheme") == 6 and key == "tertiaryText":
                coverage.append(tuple(white_ink(im) for im in (react.crop(box), target, native_crop)))
            residual[key, ink(target) == ink(native_crop),
                     target.getextrema() == native_crop.getextrema()] += 1
        counts[cases[n].get("scheme", int(cases[n]["dark"])), name, dx, dy,
               scores[0][0] >= 10, best >= 10] += 1
print("scheme reference dx dy failed-before failed-after count")
for group, count in sorted(counts.items()):
    print(*group, count)
print("Non-neutral crops", dict(colored))
print("Gray residuals by slot, same ink bounds, same channel extrema", dict(residual))
if coverage:
    print("Mean white equivalent pixels (Chrome, gray, native)", len(coverage),
          [round(sum(values)/len(values), 3) for values in zip(*coverage)])
