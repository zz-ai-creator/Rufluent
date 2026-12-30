"""Separate caption and track differences without changing the full-region gate."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

root, reference = map(Path, sys.argv[1:])
report = json.loads((root / "report.json").read_bytes())
rows = []
for key, case in report["cases"].items():
    scale = int(key.split("-")[1])
    states = json.loads((reference / (key + ".json")).read_bytes())["states"]
    for frame, regions in case["regions"].items():
        filename = f"{key}-{frame}.png"
        images = [Image.open(folder / filename).convert("RGB") for folder in (root, reference)]
        red, green, blue = ImageChops.difference(*images).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        for row in states[frame]["rows"]:
            label = row["label"]
            counts = {}
            for part in ("track", "caption"):
                box = row[part]
                x, y = box["x"], box["y"]
                bounds = (x, y, x + box["width"], y + box["height"])
                crop = diff.crop(tuple(round(v * scale) for v in bounds))
                counts[part] = sum(crop.histogram()[9:])
            total = regions[label][1]
            rows.append(dict(key=key, frame=frame, label=label, total=total,
                             other=total-sum(counts.values()), **counts))

(root / "regions.json").write_text(json.dumps(rows, indent=2))
failed = {(k, frame, label) for k, frame, label, kind, _ in report["issues"] if kind == "pixels"}
for row in rows:
    if row["label"] == "Sync" and (row["key"], row["frame"], "Sync") in failed:
        print(row)
