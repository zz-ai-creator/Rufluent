"""Locate changes between saved Popover edge captures without moving either crop."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


def load(file):
    return json.loads(file.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mask(image, web):
    assert image.size == web.size
    red, green, blue = ImageChops.difference(image.convert("RGB"), web.convert("RGB")).split()
    largest = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    return largest.point(lambda channel: 255 if channel > 8 else 0)


def compare(web, before, after, metrics, scale):
    """Partition new over-limit pixels using the Chrome panel center in the current frame."""
    cx, cy = (round((metrics[pos] + metrics[size] / 2) * scale)
              for pos, size in (("x", "width"), ("y", "height")))
    previous = mask(before, web)
    current = mask(after, web)
    added = ImageChops.subtract(current, previous)

    def within(half_width, half_height):
        w, h = half_width * scale, half_height * scale
        assert 0 <= cx - w and cx + w <= web.width and 0 <= cy - h and cy + h <= web.height
        return added.crop((cx - w, cy - h, cx + w, cy + h)).histogram()[255]

    text = within(28, 9)
    button = within(50, 18)
    total = added.histogram()[255]
    return dict(before=previous.histogram()[255], after=current.histogram()[255],
                added=total, text=text, surround=button - text, outside=total - button)


def capture(root):
    info = load(root / "capture.json")
    assert info["entry"] == ["rufluent-popovers", "examples/popovers/src/Edges.rv"]
    return info["files"]


def audit(reference, before, after):
    first, second = capture(before), capture(after)
    frames = {}
    totals = Counter()
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for motion in ("no-preference", "reduce"):
                key = f"{theme}-{scale}-{motion}"
                states = load(reference / f"{key}.json")["states"]
                times = (0, 1) if motion == "reduce" else (0, 50, 100, 200, 300, 400)
                stages = ("Details", "Status", "Share", "Options", "reopen")
                assert [(s["stage"], s["ms"]) for s in states] == [(n, t) for n in stages for t in times]
                for state in states:
                    name = f"{key}-{state['stage']}-{state['ms']}.png"
                    assert state["frames"] == [digest(reference / name)] * 5
                    for root, hashes in ((before, first), (after, second)):
                        assert hashes[str(root / name)] == digest(root / name)
                    with Image.open(reference / name) as web, Image.open(before / name) as a, Image.open(after / name) as b:
                        assert web.size == (600 * scale, 400 * scale)
                        row = compare(web, a, b, state["metrics"], scale)
                    frames[name] = row
                    totals.update(row)
    assert len(frames) == 160
    return dict(before=digest(before / "capture.json"), after=digest(after / "capture.json"),
                totals=totals, frames=frames)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "before", "after"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.reference, args.before.resolve(), args.after.resolve()), indent=2))
