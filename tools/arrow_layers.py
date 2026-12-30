"""Compare independent browser layers. This diagnostic does not grade native images."""
import argparse
from hashlib import sha256
import json
from math import ceil, floor, sqrt
from pathlib import Path

from PIL import Image


def coverage(distance):
    return min(1, max(0, distance + .5))


def compare(image, meta, scale, index, row):
    side = meta["cell"] * scale
    width, angle = row["width"], row["angle"]
    direction = {-45: 1, 135: -1}[angle]
    # The layout origin snaps before rotation. The polygon keeps its CSS width.
    pivot = width / 2
    center = (meta["cell"] / 2 + pivot - ceil(pivot - .5)) * scale
    size = (width + 2) * scale
    snapped = floor(width + 2.5) * scale
    tiles = {key: image.crop((i * side, index * side, (i + 1) * side, (index + 1) * side)).load()
             for i, key in enumerate(meta["columns"])}
    errors = {}
    for y in range(side):
        for x in range(side):
            u = size / 2 + direction * (x - y) / sqrt(2)
            v = size / 2 + direction * (x + y + 1 - 2 * center) / sqrt(2)
            left, bottom, diagonal = u, size - v, (v - u) / sqrt(2)
            clip = coverage(left) * coverage(bottom) * coverage(diagonal)
            rect = coverage(min(u, v, snapped - u, snapped - v))
            p = {name: data[x, y] for name, data in tiles.items()}
            composite = p["mask"] * p["square"] / 255
            for label, actual, predicted in (
                ("padding", p["bordered"], p["padding"]),
                ("single", p["bordered"], p["single"]),
                ("child", p["bordered"], p["child"]),
                ("square", p["square"], 255 * rect),
                ("product", p["bordered"], composite),
                ("nearest", p["triangle"], p["bordered"] * coverage(min(left, bottom, diagonal))),
                ("polygon", p["triangle"], p["bordered"] * clip),
                ("combined", p["triangle"], composite * clip),
            ):
                error = abs(actual - round(predicted))
                stats = errors.setdefault(label, {"peak": 0, "over8": 0})
                stats["peak"] = max(error, stats["peak"])
                stats["over8"] += int(error > 8)
    return {**row, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    root = parser.parse_args().reference
    meta = json.loads((root / "meta.json").read_bytes())
    report = {}
    for scale in (1, 2):
        path = root / f"{scale}.png"
        if meta["hashes"][str(scale)] != [sha256(path.read_bytes()).hexdigest()] * 5:
            raise ValueError(f"Unstable or changed image {path}")
        image = Image.open(path).convert("L")
        if image.size != tuple(meta["cell"] * scale * len(meta[k]) for k in ("columns", "rows")):
            raise ValueError(f"Unexpected dimensions {image.size}")
        cases = [compare(image, meta, scale, i, row) for i, row in enumerate(meta["rows"])]
        report[scale] = cases
        for label in cases[0]["errors"]:
            results = [c["errors"][label] for c in cases]
            print(scale, label, max(r["peak"] for r in results), sum(r["over8"] for r in results))
    (root / "layers.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
