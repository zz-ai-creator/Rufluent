"""Measure a transformed SVG against the 100 ms React message entrance."""
import hashlib
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
reference, probe = map(Path, sys.argv[1:])
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / (key + "-no-preference-both.json")).read_bytes())
        test = json.loads((probe / (key + ".json")).read_bytes())
        assert web["version"] == test["version"] == "9.75.0" and web["browser"] == test["browser"]
        state, = (s for s in web["states"] if s["stage"] == "resume" and s["ms"] == 100)
        svg = [p for p in state["parts"] if p["part"] == "svg"][-1]
        x, y, w, h = [svg[k] * scale for k in ("x", "y", "width", "height")]
        box = (math.floor(x), math.floor(y), math.ceil(x+w), math.ceil(y+h))

        def read(root, entry):
            path = root / entry["shot"]
            assert entry["frames"] == [hashlib.sha256(path.read_bytes()).hexdigest()] * 5
            with Image.open(path) as image:
                assert image.size == (640 * scale, 360 * scale)
                return image.convert("RGB").crop(box)

        expected = read(reference, state)
        for name, row in zip(("path", "svg", "row", "layout", "layer"), test["records"], strict=True):
            assert name == row["mode"] and row["metrics"]["height"] == state["bar"]["height"]
            red, green, blue = ImageChops.difference(expected, read(probe, row)).split()
            delta = ImageChops.lighter(ImageChops.lighter(red, green), blue)
            print(key, name, delta.getextrema()[1], sum(delta.histogram()[9:]))
