"""Check Chromium layer boundaries separately from the native navigation gate."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
reference, coarse, edges, pixels, controls = map(Path, sys.argv[1:])
versions = set()


def read(root, scale):
    data = json.loads((root / f"{scale}.json").read_bytes())
    assert data["version"] == "9.75.0" and data["scale"] == scale
    versions.add(data["browser"])
    return data


def colored(im, scale, rect):
    x, y, w, h = rect
    box = tuple(round(scale * v) for v in (x+4, y+4, x+w-4, y+h-4))
    red, green, blue = im.crop(box).split()
    return red.tobytes() != green.tobytes() or green.tobytes() != blue.tobytes()


def verify_geometry(row, scale):
    x, y, w, h, bx, by, bw, bh = row["dims"]
    # Include the measured focus outline on all sides of the second box.
    assert (bw, bh) == (96, 32)
    assert w == row["width"] and by-2-(y+h) == row["gap"]
    width = max(x+w, bx+bw+2) - min(x, bx-2)
    height = max(y+h, by+bh+2) - min(y, by-2)
    extra = width*height - w*h - (bw+4)*(bh+4)
    merged = any(layer[:2] == [width, height] and "Overlap" in layer[4]
                 for layer in row["visible"])
    assert merged == (extra <= 10000*scale**2), (scale, w, row["gap"], extra, merged)
    return merged


for root, scales, widths, n in [
    (coarse, [1, 1.5, 2], [160, 240, 320], 14),
    (edges, [1, 1.25, 1.5, 1.75, 2], [160, 200, 240, 280, 320], 11),
    (pixels, [1, 1.25, 1.3, 1.4, 1.49, 1.5, 2], [240], 11),
]:
    total = 0
    for scale in scales:
        rows = read(root, scale)["data"]
        assert len(rows) == n*len(widths)
        for width in widths:
            series = [r for r in rows if r["width"] == width]
            assert len(set(r["gap"] for r in series)) == n
            flags = []
            for row in series:
                merged = verify_geometry(row, scale)
                flags.append(merged)
                total += 1
                if root == pixels:
                    im = Image.open(root / f"{scale}-{row['gap']}.png").convert("RGB")
                    assert colored(im, scale, row["dims"][:4]) == (scale < 1.5 or not merged)
                    assert colored(im, scale, row["dims"][4:]) == (not merged)
            if root != coarse:
                assert flags == [True]*6 + [False]*5
    print(root.name, total)

kinds = {"base", "flat", "status", "noMotion", "isolated", "local", "transparent",
         "zero", "auto", "cancelRotate", "cancelOpacity", "cancel"}
for scale in (1, 2):
    rows = read(controls, scale)["states"]
    assert len(rows) == len(kinds)*3
    for frame in (1, 2, 8):
        series = [r for r in rows if r["frame"] == frame]
        assert {r["kind"] for r in series} == kinds
        for row in series:
            kind = row["kind"]
            im = Image.open(controls / f"{scale}-{frame}-{kind}.png").convert("RGB")
            if kind == "base":
                expected = Image.open(reference / f"light-{scale}-{frame}.png").convert("RGB")
                assert im.size == expected.size and ImageChops.difference(im, expected).getbbox() is None
            text = {label: colored(im, scale, rect) for label, *rect in row["rects"]}
            if scale == 2:
                gray = kind not in {"auto", "cancel", "cancelRotate"} and (kind != "zero" or frame == 8)
                assert text["Settings"] != gray, (frame, kind, text)
                assert text["After" if frame == 8 else "Change view"] != gray
                assert text["Files collapsed" if frame == 1 else "Files expanded"] == (kind != "status")
    print("controls", scale, len(rows))
assert len(versions) == 1
print("Chrome", versions.pop())
