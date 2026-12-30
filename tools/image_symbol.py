"""Check pinned Chromium artwork independently of the native image comparator."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

# chromium/src @ 10dd61837d691a3d5d04baff8fba232877338837
# webkit/glue/resources/default_{100,200}_percent/broken_image.png
SOURCES = (
    "efcb5c77b9b97421b60982637d0a3d1e352b0275f294be3c62173743b3f0d8ee",
    "072fb1710ffa7096a8ef3842ac168b1e774d8879054eedad39bc947306389c2d",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("png", type=Path, nargs=2, help="upstream PNGs in 1x, 2x order")
    parser.add_argument("--notice", type=Path, action="append", default=[],
                        help="generated LICENSE-Chromium.txt to verify")
    args = parser.parse_args()
    for notice in args.notice:
        content = notice.read_bytes().replace(b"\r\n", b"\n")
        start = content.index(b"// Copyright 2014 The Chromium Authors.")
        assert hashlib.sha256(content[start:]).hexdigest() == (
            "7a209dd1b94cabdb5ea9c6f9164b9546ffa5daaa671e7767d49510db055f5c51"
        ), notice
    for scale, (path, expected) in enumerate(zip(args.png, SOURCES, strict=True), 1):
        assert digest(path) == expected, path
        with Image.open(path) as source:
            assert source.size == (14 * scale, 16 * scale)
            symbol = source.convert("RGBA").resize((16 * scale,) * 2, Image.Resampling.BILINEAR)
        for theme in ("light", "dark"):
            frame = args.reference / f"{theme}-{scale}-LE.png"
            meta = json.loads(frame.with_suffix(".json").read_bytes())
            assert meta["frames"] == [digest(frame)] * 5
            row, = (r for r in meta["rows"] if r["label"] == "Preview")
            x, y = (round(row[k] * scale) for k in ("x", "y"))
            with Image.open(frame) as image:
                web = image.convert("RGB")
            background = web.getpixel((x - scale, y))
            tile = Image.new("RGBA", symbol.size, background)
            tile.alpha_composite(symbol)
            crop = web.crop((x, y, x + symbol.width, y + symbol.height))
            diff = ImageChops.difference(tile.convert("RGB"), crop)
            peak = max(hi for _, hi in diff.getextrema())
            print(frame.name, peak)
            assert peak <= 1


if __name__ == "__main__":
    main()
