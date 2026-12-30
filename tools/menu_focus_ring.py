"""Measure the previously affected scanlines of the animated menu outline offline."""
import argparse
import json
from math import floor
from pathlib import Path

from PIL import Image, ImageChops

from menu_popup_edges import SOURCE, VIEWPORT, check_reference
from visual_matrix import digest


def bands(state):
    # Preserve the original 126 upper and 122 lower pixels at 1x.
    # The lower sample excludes two extra pixels of corner at each end.
    x, _, width, _ = state["box"]
    _, y, _, height = state["labels"][0]["box"]
    assert int(x) == x and width == 138 and abs(height - 20) < 0.00001
    top, bottom = floor(y - 8), floor(y + height + 8)
    left, right = int(x), int(x + width)
    return ((left + 6, top, right - 6, top + 1),
            (left + 8, bottom, right - 8, bottom + 1))


def measure(web, native, state):
    assert web.size == native.size == VIEWPORT
    result = {}
    for name, box in zip(("upper", "lower"), bands(state), strict=True):
        x, y, right, bottom = box
        assert 0 <= x < right <= web.width and 0 <= y < bottom <= web.height
        diff = ImageChops.difference(web.crop(box).convert("RGB"), native.crop(box).convert("RGB"))
        r, g, b = diff.split()
        levels = ImageChops.lighter(ImageChops.lighter(r, g), b)
        result[name] = dict(box=box, peak=levels.getextrema()[1], over8=sum(levels.histogram()[9:]))
    return result


def audit(reference, native):
    capture = json.loads((native / "capture.json").read_bytes())
    assert capture["package"] == "rufluent-menus" and capture["source"]["path"].replace("\\", "/") == SOURCE
    frames = {}
    for theme in ("light", "dark"):
        for mode in (0, 1):
            key = f"{theme}-1-no-preference-{mode}"
            ref = json.loads((reference / f"{key}.json").read_bytes())
            check_reference(ref, theme, 1, "no-preference", mode)
            for state in ref["states"]:
                if state["ms"] not in (100, 200, 300):
                    continue
                name = f"{key}-{state['stage']}-{state['ms']}.png"
                assert [digest(reference / name)] * 5 == state["hashes"]
                assert digest(native / name) == capture["hashes"][name]
                with Image.open(reference / name) as web, Image.open(native / name) as actual:
                    frames[name] = measure(web, actual, state)
    assert len(frames) == 24
    rows = [row for pair in frames.values() for row in pair.values()]
    return dict(frames=frames, pixels=sum(r["box"][2] - r["box"][0] for r in rows),
                peak=max(r["peak"] for r in rows), over8=sum(r["over8"] for r in rows))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    args = parser.parse_args()
    report = audit(args.reference, args.native)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["over8"])))
