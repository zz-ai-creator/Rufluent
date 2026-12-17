"""Compare rendered button surfaces and straight stroke segments at the requested DPI."""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1] / ".local"
size = sys.argv[2] if len(sys.argv) > 2 else "medium"
row = ("small", "medium", "large").index(size)
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 100
assert dpi in (100, 125, 150)
scale = dpi / 100
cw, ch = round(144 * scale), round(56 * scale)
baseline = root / ("button-press" + (f"-{dpi}" if dpi != 100 else "") + (f"-{size}" if row != 1 else ""))
out = root / sys.argv[1] / baseline.name
cases = json.loads((baseline / "tests.json").read_text(encoding="utf8"))
assert [c["id"] for c in cases] == list(range(9))
rows = []
profiles = []
proof = Image.new("RGB", (cw * 5 * 2, ch * 9))
for case in cases:
    n = case["id"]
    assert case.get("dpi", 100) == dpi
    assert case.get("size", "medium") == size and len(case["steps"]) == 50
    for i, step in enumerate(case["steps"]):
        col = step["col"]
        assert col == i // 10
        phase = i % 10
        assert step["state"] == [phase in (1, 2, 3, 6, 7, 8), phase in (1, 3, 6, 7, 8)]
        assert step["key"] == ("move", "down", "move", "move", "up", "Escape", "down", "move", "move", "up")[phase]
        left, top, width, height = step["box"]
        stroke = (2 if n >= 7 and phase != 5 else 1) * scale
        assert abs(step.get("stroke", stroke / scale) * scale - stroke) < 0.01
        expected_height = ((22, 30, 38)[row] + (2 if row == 1 and n >= 7 else 0)) * scale + 2 * stroke
        assert width == (64 if row == 0 else 96) and abs(height * scale - expected_height) < 0.05, (n, i, width, height)
        x, y, right, bottom = [int(v * scale + 0.5) for v in (left, top, left + width, top + height)]
        w, h = right - x, bottom - y
        # Compare the first fully covered row at either edge. A rounded
        # half-pixel position otherwise samples different coverage on each side.
        first_row = math.ceil(top * scale)
        last_row = math.floor((top + height) * scale) - 1
        edge = int(step["radius"] * scale) + 1
        assert 0 < edge < w // 2
        a = Image.open(baseline / f"react-{n}-{i}.png").convert("RGB")
        b = Image.open(out / f"native-{n}-{i}.png").convert("RGB")
        assert a.size == (cw, ch) and b.size == (cw * 5, ch * 9)
        b = b.crop((cw * col, ch * row, cw * (col + 1), ch * (row + 1)))
        if phase == 1:
            proof.paste(a, (2 * cw * col, n * ch))
            proof.paste(b, (2 * cw * col + cw, n * ch))
        if col == 1 and phase == 5:
            # The high contrast theme paints a bright outline here instead.
            for image in (a, b):
                outer = image.getpixel((cw // 2, math.ceil((top + height) * scale)))
                canvas = image.getpixel((0, 0))
                if n == 6:
                    assert sum(outer) > sum(canvas), (n, i, outer, canvas)
                else:
                    assert sum(outer) < sum(canvas), (n, i, outer, canvas)
        samples = []
        strips = []
        for image in (a, b):
            data = np.asarray(image, dtype=int)[y:y+h, x:x+w]
            strips.append(np.asarray(image, dtype=int)[math.floor(top * scale):math.ceil((top + height) * scale), x+edge:right-edge])
            samples.append([data, data[round(6*scale):-round(6*scale), round(5*scale):round(10*scale)], data[first_row-y, edge:-edge], data[last_row-y, edge:-edge], data[:edge, :edge]])
        for side in ("top", "bottom"):
            for depth in range(round(scale * 4)):
                offset = depth if side == "top" else -1-depth
                first, second = (strip[offset] for strip in strips)
                diff = np.abs(first-second)
                profiles.append([n, col, i, side, depth, *first[len(first)//2], *second[len(second)//2],
                                 float(diff.mean()), int(diff.max())])
        for name, first, second in zip(("button", "fill", "top", "bottom", "corner"), *samples, strict=True):
            diff = np.abs(first - second)
            mae = float(diff.mean())
            maximum = int(diff.max())
            ok = mae < 10 if name in ("button", "corner") else maximum <= 1
            rows.append([n, col, i, step["key"], *step["state"], name, mae, maximum, ok])
proof.save(out / "pressed.png")
with (out / "pixels.csv").open("w", newline="", encoding="utf8") as f:
    writer = csv.writer(f)
    writer.writerow(["scheme", "column", "step", "event", "active", "styled", "region", "mae", "maximum", "pass"])
    writer.writerows(rows)
with (out / "stroke-profiles.csv").open("w", newline="", encoding="utf8") as f:
    writer = csv.writer(f)
    writer.writerow(["scheme", "column", "step", "side", "physical_depth", "chrome_r", "chrome_g",
                     "chrome_b", "slint_r", "slint_g", "slint_b", "mae", "maximum"])
    writer.writerows(profiles)
bad = [row for row in rows if not row[-1]]
print(len(rows), "regions,", len(bad), "failures", bad[:3])
assert len(rows) == 2250 and not bad
