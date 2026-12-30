"""Compare an initial large AvatarGroup with the normal Resize transition."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


def frame(path, hashes=None):
    if hashes is not None and hashes != [hashlib.sha256(path.read_bytes()).hexdigest()] * 5:
        raise ValueError(f"Capture mismatch or unstable frames in {path}")
    with Image.open(path) as image:
        return image.convert("RGB")


def compare(a, b):
    if a.size != b.size:
        raise ValueError("Frame dimensions differ")
    red, green, blue = ImageChops.difference(a, b).split()
    peak = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    mask = peak.point(lambda x: 255 if x > 8 else 0)
    return dict(peak=peak.getextrema()[1], over8=mask.histogram()[255], bounds=mask.getbbox())


def rect(box):
    return [box[k] for k in ("x", "y", "width", "height")]


def profile(args, key):
    source = json.loads((args.reference / f"{key}.json").read_text(encoding="utf8"))
    state = source["states"][2]
    cold = json.loads((args.cold / f"{key}.json").read_text(encoding="utf8"))
    expected = [
        dict(name=g["name"], box=rect(g["box"]),
             children=[[item["name"], rect(item["avatar"])] for item in g["items"]])
        for g in state["groups"]
    ]
    if not source["localDir"] or state["action"] != "Enter" or cold["groups"] != expected:
        raise ValueError(f"Different scenario or geometry for {key}")
    resized = frame(args.reference / f"{key}-2.png", state["hashes"])
    initial = frame(args.cold / f"{key}.png", cold["hashes"])
    native = frame(args.native / f"{key}-2.png")
    return dict(chrome=compare(resized, initial), resized=compare(resized, native),
                initial=compare(initial, native))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("reference", "cold", "native"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    result = {key: profile(args, key) for key in ("light-1", "light-2", "dark-1", "dark-2")}
    print(json.dumps(result, indent=2))
