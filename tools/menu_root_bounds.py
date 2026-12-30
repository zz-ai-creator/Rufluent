"""Separate the documented F2 rounding from new root-menu differences."""
import argparse
from itertools import product
import json
from math import floor
from pathlib import Path

from menu_root_transition import boxes, check_reference, close_box, edges, origin, settled_boxes
from visual_matrix import digest


def retained_f2(state, scale, duration, row):
    """Only the resting shortcut has a fractional edge on this fixture."""
    if state["ms"] != duration or row["name"] != "box/F2" or row["peak"] > 1:
        return False
    rtl = state["dir"] == "rtl"
    x, y = origin(state)
    shortcut = [x + (11 if rtl else 110.671875), y + 45, 16.328125, 20]
    if not close_box(row["layout"], shortcut):
        return False
    x, y, w, h = shortcut
    enclosed = list(edges(shortcut, scale))
    snapped = [floor(v + 0.5)*scale for v in (x, y, x+w, y+h)]
    return row["expected"] == enclosed and row["actual"] == snapped and snapped != enclosed


def audit(reference, native):
    report = json.loads((native / "report.json").read_bytes())
    capture = json.loads((native / "capture.json").read_bytes())
    assert capture["package"] == "rufluent-menus"
    entry = Path(capture["source"]["path"]).as_posix()
    assert entry in ("examples/menus/src/PopupResize.rv", "examples/menus/src/PopupCorners.rv")
    corners = entry.endswith("/PopupCorners.rv")
    remaining = report["issues"].copy()
    retained = []
    seen = set()
    fields = (("light", "dark"), (1, 2), ("no-preference", "reduce"), ("ltr", "rtl"), (336, 240))
    for args in product(*fields):
        key = "-".join(map(str, args))
        case = report["cases"][key]
        seen.add(key)
        ref = json.loads((reference / (key + ".json")).read_bytes())
        check_reference(ref, *args, corners=corners)
        scale = ref["scale"]
        duration = ref["timing"][0]["duration"]
        for i, (frame, state) in enumerate(zip(case["frames"], ref["states"], strict=True)):
            assert (frame["stage"], frame["ms"]) == (state["stage"], state["ms"])
            name = f"{key}-{state['stage']}-{state['ms']}.png"
            assert state["hashes"] == [digest(reference / name)] * 5
            assert capture["hashes"][name] == digest(native / name)
            for row, web, logical in zip(frame["regions"][:5], boxes(state), settled_boxes(state), strict=True):
                assert row["expected"] == list(edges(web, scale))
                if not close_box(row["layout"], logical) or not retained_f2(state, scale, duration, row):
                    continue
                issue = [key, i, row["name"], "paint", row["expected"], row["actual"]]
                remaining.remove(issue)
                retained.append(issue)
    assert set(report["cases"]) == seen
    return dict(source=entry, report=digest(native / "report.json"), strict=len(report["issues"]),
                retained=retained, remaining=remaining)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("native", type=Path)
    args = parser.parse_args()
    result = audit(args.reference, args.native)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["remaining"])))
