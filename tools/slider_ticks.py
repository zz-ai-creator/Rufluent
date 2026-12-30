"""Check explicit step marks independently of the full slider pixel budget."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image

if not __debug__:
    raise RuntimeError("Assertions required")
reference, native = map(Path, sys.argv[1:])
report = {"samples": [], "implicit": [], "issues": []}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        states = json.loads((reference / (key + ".json")).read_bytes())["steps"]
        for state in states:
            if not state.get("frame"):
                continue
            image = key + "-" + state["frame"] + ".png"
            assert state["frames"] == [hashlib.sha256((reference / image).read_bytes()).hexdigest()] * 5
            web, actual = (Image.open(folder / image).convert("RGB") for folder in (reference, native))
            assert web.size == actual.size
            background = web.getpixel((0, 0))
            for row in state["rows"]:
                rail, knob = row["rail"], row["thumb"]
                axis, length, cross, thickness = ("x", "width", "y", "height")
                if row["orientation"] == "vertical":
                    axis, length, cross, thickness = cross, thickness, axis, length
                center = round((rail[cross] + rail[thickness] / 2) * scale)
                start = round((rail[axis] + rail[thickness]) * scale)
                end = round((rail[axis] + rail[length] - rail[thickness]) * scale)
                lo = (knob[axis] - 1) * scale
                hi = (knob[axis] + knob[length] + 1) * scale

                def marks(source):
                    return [p for p in range(start, end) if not lo <= p < hi and
                            source.getpixel((p, center) if axis == "x" else (center, p)) == background]

                expected, observed = marks(web), marks(actual)
                explicit = row["stepAttribute"] is not None
                assert bool(expected) == explicit, (image, row["label"], expected)
                report["samples" if explicit else "implicit"].append(dict(frame=image, label=row["label"],
                                              expected=expected, actual=observed))
                if expected != observed:
                    report["issues"].append([image, row["label"], len(set(expected) ^ set(observed))])
assert len(report["samples"]) == 80 and len(report["implicit"]) == 200
(native / "ticks.json").write_text(json.dumps(report, indent=2))
print(len(report["samples"]), "explicit,", len(report["implicit"]), "implicit,", len(report["issues"]), "mismatches")
sys.exit(int(bool(report["issues"])))
