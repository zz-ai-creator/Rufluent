"""Compare identical field layouts with and without Chromium LCD antialiasing.

Diagnostic only. Never replace the normal Chrome captures or acceptance scores.
"""
import csv
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parents[1] / ".local/field-controls"
gray = root / "grayscale"


def load(folder):
    return json.loads((folder / "tests.json").read_text(encoding="utf-8"))


def mae(a, b, box):
    return sum(ImageStat.Stat(ImageChops.difference(a.crop(box), b.crop(box))).mean) / 3


tests = load(root)
if len(tests) != 18 or tests != load(gray):
    raise ValueError("Different React cases or bounding boxes")
rows = []
for case in tests:
    i = case["id"]
    normal, alternate, native = [
        Image.open(path).convert("RGB") for path in
        (root / f"{i}.png", gray / f"{i}.png", root / f"native-{i}.png")
    ]
    if not (normal.size == alternate.size == native.size == (990, 360)):
        raise ValueError(f"Frame dimensions mismatch in {i}")
    for slot, x, y, w, h in case["boxes"]:
        if slot != "fui-Label":
            continue
        box = tuple(round(v) for v in (x, y, x+w, y+h))
        rows.append([i, x, y, mae(normal, native, box),
                     mae(alternate, native, box), mae(normal, alternate, box)])
if len(rows) != 162 or not any(row[-1] for row in rows):
    raise ValueError("Missing label or ineffective LCD toggle")
with (gray / "labels.csv").open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["case", "x", "y", "normal_native", "gray_native", "normal_gray"])
    writer.writerows(rows)
for row in rows:
    if row[3] >= 10:
        print(row[:3], [round(value, 3) for value in row[3:]])
print("Label count", len(rows), "normal / grayscale exceeding threshold",
      sum(row[3] >= 10 for row in rows), sum(row[4] >= 10 for row in rows))
