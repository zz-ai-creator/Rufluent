"""Explain submenu draw bounds without modifying the strict comparison."""
import argparse
from collections import Counter
import json
from math import ceil, floor
from pathlib import Path

from menu_child_transition import PATHS, boxes, check_reference, close_box, edges, settled_boxes
from visual_matrix import digest


def projected_edges(layout, scale, side, ms):
    """Reconstruct the two rounding stages of a translated software draw."""
    x, y, w, h = layout
    if ms == 400:
        # A settled, untransformed panel snaps to the logical pixel grid.
        return tuple(floor(v + 0.5) * scale for v in (x, y, x+w, y+h))
    t = (ms / 400) ** (1/3)
    offset = 10 * scale * (1 - t*t*(3-2*t))
    dx, dy = {"left-start": (offset, 0), "right-start": (-offset, 0), "top": (0, offset)}[side]
    left, top, right, bottom = edges(layout, scale)
    return floor(left+dx), floor(top+dy), ceil(right+dx), ceil(bottom+dy)


def audit(reference, native):
    report = json.loads((native / "report.json").read_bytes())
    capture = json.loads((native / "capture.json").read_bytes())
    assert capture["package"] == "rufluent-menus"
    assert Path(capture["source"]["path"]).as_posix() == "examples/menus/src/PopupChild.rv"
    changes = []
    counts = Counter()
    checked = 0
    for key, case in report["cases"].items():
        theme, scale, mode, start = key.split("-")
        scale = int(scale)
        ref = json.loads((reference / (key + ".json")).read_bytes())
        widths, = (path for path in PATHS if path[0] == int(start))
        check_reference(ref, theme, scale, int(mode), widths)
        for i, (frame, state) in enumerate(zip(case["frames"], ref["states"], strict=True)):
            ms = state["ms"]
            assert (frame["ms"], frame["stage"]) == (ms, state["stage"])
            name = f"{key}-{state['stage']}-{ms}.png"
            assert state["hashes"] == [digest(reference / name)] * 5
            assert capture["hashes"][name] == digest(native / name)
            for row, web, logical in zip(frame["regions"][:5], boxes(state), settled_boxes(state), strict=True):
                assert close_box(row["layout"], logical)
                expected = list(edges(web, scale))
                assert row["expected"] == expected
                projection = list(projected_edges(row["layout"], scale, state["side"], ms))
                actual = row["actual"]
                checked += 1
                counts["unexplained"] += int(projection != actual)
                if expected != actual:
                    counts["settled" if ms == 400 else "moving"] += 1
                    changes.append(dict(case=key, frame=i, name=row["name"], expected=expected,
                                        actual=actual, projection=projection, peak=row["peak"]))
    assert checked == 1760
    assert [[r["case"], r["frame"], r["name"], "paint", r["expected"], r["actual"]] for r in changes] == [
        issue for issue in report["issues"] if issue[3] == "paint"]
    return dict(checked=checked, counts=counts, strictIssues=len(report["issues"]), changes=changes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.reference, args.native), indent=2))
