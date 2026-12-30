"""Compare submenu text in saved --child-resize and --child-heading captures.

Use the measured panel origins, never a pixel search. This report is
independent of the viewport and placement checks in menu_popup_direction.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from PIL import Image, ImageChops

from menu_popup_direction import check_child, check_group, wrapped_lines
from visual_matrix import digest


def crop(image, line, shift, scale):
    x, y, w, h = (line[k] for k in ("x", "y", "width", "height"))
    dx, dy = (v * scale for v in shift)
    # A fractional shift changes the sampling phase. Do not round it away.
    assert int(dx) == dx and int(dy) == dy
    left, top, right, bottom = (round(v * scale) for v in (x - 4, y - 4, x + w + 4, y + h + 4))
    box = (left + int(dx), top + int(dy), right + int(dx), bottom + int(dy))
    assert 0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height
    return image.crop(box).convert("RGB")


def lines(state, frame, scale, web, native):
    assert frame["focus"] == state["focus"]
    panel = state["panels"][1]
    measured, = [r for r in frame["regions"] if r["name"] == "panels/" + panel["text"]]
    x, y, w, h = panel["box"]
    nx, ny, nw, nh = measured["native"]
    assert measured["web"] == panel["box"] and (nw, nh) == (w, h)
    result = {}
    for key, line in wrapped_lines(state):
        if int(key.split("/")[1]) >= 3:
            relative = (line["x"] - x, line["y"] - y, line["width"], line["height"])
            result[key] = relative, crop(web, line, (0, 0), scale), crop(native, line, (nx - x, ny - y), scale)
    assert len(result) == (7 if "headers" in state else 5)
    return result


def peak(a, b):
    assert a.size == b.size
    return max(high for _, high in ImageChops.difference(a, b).getextrema())


def compare(first, second):
    assert first.keys() == second.keys()
    for key, (box, web, native) in first.items():
        other, web2, native2 = second[key]
        assert box == other
        yield dict(line=key, web=peak(web, web2), native=peak(native, native2))


def audit(reference, native):
    capture = json.loads((native / "capture.json").read_bytes())
    report = json.loads((native / "report.json").read_bytes())
    assert capture["package"] == "rufluent-menus"
    entry = Path(capture["source"]["path"]).as_posix()
    heading = entry == "examples/menus/src/PopupHeading.rv"
    assert heading or entry == "examples/menus/src/PopupChild.rv"
    open_frames = range(1, 4 if heading else 8)
    comparisons = defaultdict(list)
    for theme in ("light", "dark"):
        for scale in (1, 2):
            samples = {}
            for mode, provider in enumerate(("ltr", "rtl", "rtl", "ltr")):
                key = f"{theme}-{scale}-{mode}"
                data = json.loads((reference / f"{key}.json").read_bytes())
                assert (data["theme"], data["scale"], data["version"]) == (theme, scale, "9.75.0")
                assert data["dir"] == provider and data["local"] == ("ltr", "rtl", "ltr", "rtl")[mode]
                check_child(data["states"], theme, resize=not heading, provider=provider)
                frames = report["cases"][key]["frames"]
                assert len(frames) == len(data["states"])
                for i in open_frames:
                    state = data["states"][i]
                    assert ("headers" in state) == heading
                    if heading:
                        check_group(state, provider)
                    file = f"{key}-{i}.png"
                    assert state["hashes"] == [digest(reference / file)] * 5
                    assert capture["hashes"][file] == digest(native / file)
                    with Image.open(reference / file) as a, Image.open(native / file) as b:
                        width = 900 if heading else state["width"]
                        assert a.size == b.size == (width * scale, 360 * scale)
                        samples[mode, i] = lines(state, frames[i], scale, a, b)

            def record(group, first, second):
                for row in compare(samples[first], samples[second]):
                    comparisons[group].append(dict(theme=theme, scale=scale, first=first, second=second, **row))

            if not heading:
                for mode in range(4):
                    for i, j in ((1, 2), (3, 4), (5, 6)):
                        record("resize", (mode, i), (mode, j))
            for mode in (0, 1):
                for i in open_frames:
                    record("trigger", (mode, i), (3 - mode, i))
    return {group: dict(pairs=len(rows), changed=[r for r in rows if r["web"] or r["native"]])
            for group, rows in comparisons.items()}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.reference, args.native), indent=2))
