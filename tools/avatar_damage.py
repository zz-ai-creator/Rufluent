"""Validate Chrome partial repaints within a stationary RTL stack. No native thresholds."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def read(root, tag):
    frames = json.loads((root / f"{tag}.json").read_bytes())
    assert len(frames) == 3
    before, after = (f["boxes"] for f in frames[1:])
    assert before[-1] == after[-1]
    x, y, w, h = before[-1][-1]
    assert (w, h) == (32, 32)
    tiles = []
    for i, frame in enumerate(frames):
        image = root / f"{tag}-{i}.png"
        assert frame["sample"] == [hashlib.sha256(image.read_bytes()).hexdigest()] * 5
        with Image.open(image) as im:
            tiles.append(np.asarray(im.convert("RGB").crop((x, y, x+w, y+h)), dtype=int))
    assert np.array_equal(tiles[0], tiles[1])
    # Measured horizontal outset of the changing stacks for this Chrome fixture.
    left = min(box[0] for a, b in zip(before, after) if a != b for box in a+b)
    return left - 3 - x, tiles[1], tiles[2]


def main(root):
    cases = {p.stem: read(root, p.stem) for p in root.glob("*.json")}
    assert len(cases) == 30
    edge, initial, partial = cases["0_0"]
    assert edge == 1 and (abs(initial-partial).max(axis=2) > 8).sum() == 36
    changed = 0
    for tag, (edge, before, actual) in cases.items():
        expected = before.copy()
        if 0 < edge < expected.shape[1]:
            expected[:, edge:] = partial[:, edge:]
            changed += 1
        assert np.array_equal(actual, expected), (tag, edge, abs(actual-expected).max())
    print(len(cases), "positions,", changed, "partial tiles, all pixels matched")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
