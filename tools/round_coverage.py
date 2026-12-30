"""Measure coverage outside the box of a clipped solid child and controls."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct

from PIL import Image


_float = Struct("f")


def single(x):
    return _float.unpack(_float.pack(x))[0]


def resolved_radius(css, size):
    radius = size / 2 if css == "50%" else float(css.removesuffix("px"))
    return min(size / 2, single(radius * single(min(1, size / (2 * radius)))))


def coverage(u, v, x, y, diameter):
    # Estimate the fragment derivative from an aligned 2x2 block of pixel centers.
    r = diameter / 2
    a, b = u + .5 - x - r, v + .5 - y - r
    if not (-r - .5 <= a < r + .5 and -r - .5 <= b < r + .5):
        return 0
    if a == 0 or b == 0:
        return 0
    gradient = abs(2 * a + 1 - 2 * (u % 2)) + abs(2 * b + 1 - 2 * (v % 2))
    return round(max(0, .5 - (a * a + b * b - r * r) / gradient) * 255)


def measure(pixels, sample, sizes, cell):
    scale = sample["scale"]
    for i, size in enumerate(sizes):
        radius = resolved_radius(sample["radius"], size)
        exact = radius == size / 2
        n = size * scale
        for phase in range(4):
            x = (cell * (i % 16) + 4 + (phase & 1)) * scale
            y = (cell * (i // 16 + 4 * phase) + 4 + (phase >> 1)) * scale
            sides = [
                [(x - 1, y + j) for j in range(n)],
                [(x + n, y + j) for j in range(n)],
                [(x + j, y - 1) for j in range(n)],
                [(x + j, y + n) for j in range(n)],
            ]
            peaks = [max(pixels[u, v] for u, v in edge) for edge in sides]
            estimate = exact and sample["mode"] in ("solid", "bleed")
            error = max(abs(pixels[u, v] - (coverage(u, v, x, y, n) if estimate else 0))
                        for edge in sides for u, v in edge)
            yield dict(size=size, phase=phase, radius=radius, peaks=peaks, error=error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    root = parser.parse_args().reference
    meta = json.loads((root / "meta.json").read_bytes())
    report = {}
    totals = Counter()
    for sample in meta["samples"]:
        path = root / sample["file"]
        if sample["hashes"] != [sha256(path.read_bytes()).hexdigest()] * 5:
            raise ValueError(f"Unstable or changed image {path}")
        image = Image.open(path).convert("L")
        if image.size != (16 * meta["cell"] * sample["scale"],) * 2:
            raise ValueError(f"Unexpected dimensions {image.size}")
        rows = list(measure(image.load(), sample, meta["sizes"], meta["cell"]))
        report[path.name] = rows
        errors = [row["error"] for row in rows]
        print(path.name, sum(max(row["peaks"]) > 0 for row in rows),
              max(errors), sum(e > 1 for e in errors))
        if sample["mode"] == "solid":
            totals.update(errors)
    print("Solid child exterior peak error histogram", dict(sorted(totals.items())))
    (root / "coverage.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
