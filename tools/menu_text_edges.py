"""Inspect subpixel text in saved PopupChild images, independently of the pixel gate."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

from menu_popup_direction import check_child, check_group, wrapped_lines
from visual_matrix import digest


def count_edges(image):
    red, green, blue = image.split()
    high = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    low = ImageChops.darker(red, ImageChops.darker(green, blue))
    return sum(ImageChops.difference(high, low).histogram()[4:])


def measure(web, native, line, scale):
    x, y, w, h = (line[k] for k in ("x", "y", "width", "height"))
    bounds = tuple(round(v*scale) for v in (x, y, x+w, y+h))
    assert 0 <= bounds[0] < bounds[2] <= web.width and 0 <= bounds[1] < bounds[3] <= web.height
    # Count color in the line alone. The visual comparator checks the surrounding four CSS pixels.
    a, b = web.crop(bounds).convert("RGB"), native.crop(bounds).convert("RGB")
    peak = max(high for _, high in ImageChops.difference(a, b).getextrema())
    return dict(web=count_edges(a), native=count_edges(b), peak=peak)


def audit(reference, native, *, resize=False):
    capture = json.loads((native / "capture.json").read_bytes())
    assert capture["package"] == "rufluent-menus"
    entry = Path(capture["source"]["path"]).as_posix()
    heading = entry == "examples/menus/src/PopupHeading.rv"
    grouped = heading or entry == "examples/menus/src/PopupGroup.rv"
    assert (grouped and not resize) or entry == "examples/menus/src/PopupChild.rv"
    rows = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for mode in range(4):
                key = f"{theme}-{scale}-{mode}"
                ref = json.loads((reference / f"{key}.json").read_bytes())
                assert (ref["theme"], ref["scale"], ref["version"]) == (theme, scale, "9.75.0")
                assert ref["dir"] == ("ltr", "rtl", "rtl", "ltr")[mode]
                assert ref["local"] == ("ltr", "rtl", "ltr", "rtl")[mode]
                check_child(ref["states"], theme, resize=resize, provider=ref["dir"])
                for i, state in enumerate(ref["states"]):
                    assert ("groups" in state) == grouped
                    assert ("headers" in state) == heading
                    if grouped:
                        check_group(state, ref["dir"])
                    file = f"{key}-{i}.png"
                    assert state["hashes"] == [digest(reference / file)] * 5
                    assert digest(native / file) == capture["hashes"][file]
                    with Image.open(reference / file) as a, Image.open(native / file) as b:
                        assert a.size == b.size == (state.get("width", 900)*scale, 360*scale)
                        for name, line in wrapped_lines(state):
                            child = int(name.split("/")[1]) >= 3
                            focus = ("mail" if state["focus"] == "Mail" else "command") if child else "parent"
                            rows.append(dict(frame=file, name=name, child=child, focus=focus,
                                             **measure(a, b, line, scale)))
    groups = {}
    counts = (432, 240, 320) if resize else (240, 224, 112) if heading else (240, 160, 80)
    for label, focus, count in zip(("main", "mail", "command"), (None, "mail", "command"), counts, strict=True):
        samples = [r for r in rows if (r["focus"] == focus if r["child"] else focus is None)]
        assert len(samples) == count
        groups[label] = dict(lines=count, peak=max(r["peak"] for r in samples),
                             different=sum(r["native"] != r["web"] for r in samples))
    return dict(groups=groups, rows=rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("--child-resize", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.reference, args.native, resize=args.child_resize), indent=2))
