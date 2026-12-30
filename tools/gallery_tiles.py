"""Rank recurrent screen regions in one aligned browser batch without re-rendering."""
import argparse
import hashlib
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageChops


def rgb(path, digest):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Capture changed: {path}")
    with Image.open(BytesIO(data)) as image:
        return image.convert("RGB")


def analyze(batch, tile):
    if tile <= 0:
        raise ValueError("Expected positive tile spacing")
    report = json.loads((batch / "report.json").read_bytes())
    pairs = json.loads((batch / "pairs.json").read_bytes())
    frames = {f["id"]: f for f in report["frames"]}
    summary = report["summary"]
    if (summary["mode"] != "browser" or summary["invalid"] or not pairs or
            len(frames) != len(report["frames"]) or len(pairs) != len(frames) or
            len(pairs) != summary["inputs"] or len(pairs) != summary["compared"]):
        raise ValueError("Expected a complete browser comparison")
    if {p["id"] for p in pairs} != set(frames):
        raise ValueError("Frame IDs differ")
    viewport = None
    groups = {}
    for pair in pairs:
        key = pair["id"]
        frame = frames.pop(key)
        scale = pair["scale"]
        if type(scale) is not int or scale < 1:
            raise ValueError(f"Expected a positive integer scale for {key}")
        web = rgb(pair["web"], frame["referenceSha256"])
        native = rgb(pair["native"], frame["nativeSha256"])
        w, h = web.size
        if native.size != web.size or web.size != (frame["width"], frame["height"]) or w % scale or h % scale:
            raise ValueError(f"Invalid dimensions for {key}")
        logical = (w // scale, h // scale)
        if viewport is not None and logical != viewport:
            raise ValueError("Split batches by CSS viewport first")
        viewport = logical
        r, g, b = ImageChops.difference(web, native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
        # Scan only runs above the browser threshold. Split runs across rows and tiles.
        size = tile * scale
        hits = {}
        for run in re.finditer(rb"[\x09-\xff]+", diff.tobytes()):
            pos = run.start()
            while pos < run.end():
                y, x = divmod(pos, w)
                cell = (x // size * tile, y // size * tile)
                n = min(run.end() - pos, w - x, size - x % size)
                hits[cell] = hits.get(cell, 0) + n
                pos += n
        if sum(hits.values()) != frame["over8"]:
            raise ValueError(f"Pixel totals changed for {key}")
        pair["digests"] = (frame["referenceSha256"], frame["nativeSha256"])
        for (x, y), count in hits.items():
            box = (x * scale, y * scale, min(w, (x + tile) * scale), min(h, (y + tile) * scale))
            sample = dict(id=key, scale=scale, over8=count, peak=diff.crop(box).getextrema()[1])
            groups.setdefault((x, y), []).append(sample)
    ranked = []
    for (x, y), samples in groups.items():
        samples.sort(key=lambda s: (-s["over8"], -s["peak"], s["id"]))
        ranked.append(dict(x=x, y=y, over8=sum(s["over8"] for s in samples), samples=samples))
    ranked.sort(key=lambda g: (-g["over8"], g["y"], g["x"]))
    if sum(g["over8"] for g in ranked) != summary["over8"]:
        raise ValueError("Mismatched batch total")
    return dict(viewport=viewport, tile=tile, frames=len(pairs), over8=summary["over8"], regions=ranked), pairs


def write_crops(out, web, native, jobs):
    for name, box in jobs:
        left, right = web.crop(box), native.crop(box)
        delta = ImageChops.difference(left, right).point(lambda v: min(255, v * 4))
        row = Image.new("RGB", (left.width * 3, left.height))
        for j, part in enumerate((left, right, delta)):
            row.paste(part, (j * left.width, 0))
        row.save(out / name)


def render(result, pairs, out):
    crops = {}
    html = ['<!doctype html><meta charset="utf-8"><title>Gallery regions</title>',
            '<style>body{font:16px system-ui;margin:2rem}img{image-rendering:pixelated;max-width:100%}</style>',
            f'<h1>{result["frames"]} frames · {result["over8"]} pixels above 8</h1>',
            '<p>CSS origin · physical pixels across frames · worst sample per scale. Browser / Rust / RGB difference ×4</p>']
    for i, region in enumerate(result["regions"]):
        x, y = region["x"], region["y"]
        html.append(f'<h2>({x}, {y}) · {region["over8"]} px · {len(region["samples"])} frames</h2>')
        seen = set()
        for s in region["samples"]:
            scale = s["scale"]
            if scale in seen:
                continue
            seen.add(scale)
            w, h = result["viewport"]
            box = tuple(v * scale for v in (x, y, min(w, x + result["tile"]), min(h, y + result["tile"])))
            name = f"{i}-{scale}.png"
            crops.setdefault(s["id"], []).append((name, box))
            html.append(f'<p>{escape(s["id"])} · {scale}× · {s["over8"]} px · peak {s["peak"]}</p>'
                        f'<img width="{3 * (box[2] - box[0]) * max(1, 16 // scale)}" src="{name}" alt="Browser / Rust / delta">')
    # Keep the ranking in the page, but decode each selected frame pair once.
    for pair in pairs:
        jobs = crops.get(pair["id"])
        if not jobs:
            continue
        with rgb(pair["web"], pair["digests"][0]) as web, rgb(pair["native"], pair["digests"][1]) as native:
            write_crops(out, web, native, jobs)
    (out / "index.html").write_text("\n".join(html), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--tile", type=int, default=10, help="Grid spacing in CSS pixels")
    args = parser.parse_args()
    if args.tile <= 0:
        parser.error("--tile must be positive")
    result, pairs = analyze(args.batch, args.tile)
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-tiles-")).resolve()
    (out / "regions.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    render(result, pairs, out)
    print(out)
