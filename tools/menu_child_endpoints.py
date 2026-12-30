"""Compare the five settled submenu lines after resize, open and reopen.

The final panel origin is the same for both paths. Compare at the original
viewport coordinates, with no search or crop translation. Run with just
the combined browser reference, or add a --above-resize native capture.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

from menu_above_reference import check_resize
from menu_child_flow import crop, peak
from menu_child_transition import FIELDS, PATHS, check_reference as check_transition, line_boxes
from menu_popup_direction import check_child, wrapped_lines
from menu_popup_motion import above_lines, check_reference
from visual_matrix import digest


def compare_lines(before, after, first, second, scale):
    if before.size != after.size or before.size != (590*scale, 360*scale):
        raise ValueError("Expected a matching pair of 590 × 360 CSS pixel viewports")
    rows = []
    for (_, left), (name, right) in zip(first, second, strict=True):
        if left != right:
            raise ValueError(f"Reference geometry changed on {name}")
        a = crop(before, left, (0, 0), scale)
        b = crop(after, right, (0, 0), scale)
        rows.append(dict(line=name, peak=peak(a, b)))
    if len(rows) != 5:
        raise ValueError("Expected Mail, two title lines, one subtitle and F4")
    return rows


def compare_transition(reference, transition):
    """Check the same line at the same millisecond in two Chrome captures."""
    rows = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for mode in range(4):
                case = f"{theme}-{scale}-no-preference-{mode}"
                direct = json.loads((reference / f"{case}.json").read_bytes())
                check_reference(direct, theme, scale, "no-preference", mode, above=True)
                initial = {s["ms"]: s for s in direct["states"] if s["stage"] == "open"}
                for widths in PATHS:
                    key = f"{theme}-{scale}-{mode}-{widths[0]}"
                    data = json.loads((transition / f"{key}.json").read_bytes())
                    check_transition(data, theme, scale, mode, widths)
                    assert data["chrome"] == direct["chrome"]
                    for state in data["states"]:
                        if state["width"] != 590:
                            continue
                        ms = state["ms"]
                        prior = initial[ms]
                        a = reference / f"{case}-open-{ms}.png"
                        b = transition / f"{key}-{state['stage']}-{ms}.png"
                        assert prior["hashes"] == [digest(a)] * 5
                        assert state["hashes"] == [digest(b)] * 5
                        second = [(name, dict(zip(FIELDS, box, strict=True))) for name, box in line_boxes(state)]
                        with Image.open(a) as first, Image.open(b) as last:
                            scores = compare_lines(first.convert("RGB"), last.convert("RGB"),
                                                   above_lines(prior), second, scale)
                        rows.extend(dict(source=a.name, target=b.name, **s) for s in scores)
    assert len(rows) == 560
    return dict(renderer="browser", pairs=len(rows), peak=max(s["peak"] for s in rows),
                differences=[s for s in rows if s["peak"]])


def audit(reference, native=None):
    if native is not None:
        record = json.loads((native / "capture.json").read_bytes())
        assert record["package"] == "rufluent-menus"
        assert Path(record["source"]["path"]).as_posix() == "examples/menus/src/PopupChild.rv"

    def frame(name, state):
        assert state["hashes"] == [digest(reference / name)] * 5
        if native is not None:
            assert digest(native / name) == record["hashes"][name]
        with Image.open((native or reference) / name) as image:
            return image.convert("RGB")

    rows = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for mode in range(4):
                key = f"{theme}-{scale}-{mode}"
                resize = json.loads((reference / f"{key}.json").read_bytes())
                check_child(resize["states"], theme, resize=True, provider=resize["dir"])
                settled = resize["states"][4]
                source = f"{key}-4.png"
                before = frame(source, settled)
                first = wrapped_lines(settled)[-5:]
                for motion in ("no-preference", "reduce"):
                    case = f"{theme}-{scale}-{motion}-{mode}"
                    data = json.loads((reference / f"{case}.json").read_bytes())
                    check_reference(data, theme, scale, motion, mode, above=True)
                    for field in ("theme", "scale", "version", "chrome", "dir", "local"):
                        assert data[field] == resize[field]
                    for state in data["states"]:
                        if state["ms"] != (1 if motion == "reduce" else 400):
                            continue
                        check_resize(state, settled)
                        target = f"{case}-{state['stage']}-{state['ms']}.png"
                        after = frame(target, state)
                        for item in compare_lines(before, after, first, above_lines(state), scale):
                            rows.append(dict(source=source, target=target, **item))
    assert len(rows) == 320
    return dict(renderer="native" if native else "browser", pairs=len(rows),
                changed=[row for row in rows if row["peak"]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("native", type=Path, nargs="?")
    mode.add_argument("--transition", type=Path, help="Compare a --frames browser capture at 590 CSS px")
    args = parser.parse_args()
    result = (compare_transition(args.reference, args.transition) if args.transition
              else audit(args.reference, args.native))
    print(json.dumps(result, indent=2))
