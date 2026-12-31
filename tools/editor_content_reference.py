"""Check the archived Fluent editor content reference before native comparison."""
import argparse
import json
from pathlib import Path

from PIL import Image
from visual_matrix import digest

SIZES = ("small", "medium", "large")
KINDS = ("plain", "before", "after", "both", "disabled", "search", "customSearch")
MODES = ("standard", "custom", "custom-rtl", "standard-rtl")


def check_row(row, size, kind, mode, focus):
    i = SIZES.index(size)
    xxs, xs, sn, s, mn, m = (5, 7, 10, 12, 14, 18) if mode.startswith("custom") else (2, 4, 6, 8, 10, 12)
    assert row["name"] == f"{size}-{kind}"
    assert row["direction"] == ("rtl" if mode.endswith("rtl") else "ltr")
    assert row["box"][2:] == [264, (24, 32, 40)[i]]
    assert row["value"] == "125" and row["disabled"] is (kind == "disabled")
    active = kind == "customSearch" and size == focus
    assert row["focused"] is active
    before, after, editor = row["before"], row["after"], row["input"]
    if kind in ("search", "customSearch"):
        inset = (sn, s, mn)[i]
        assert before and after and row["dismiss"]
        assert row["gap"] == "0px" and editor["start"] == f"{sn}px"
        assert row["start"] == f"{inset}px"
        assert row["end"] == (f"{inset}px" if active else "0px")
        assert editor["end"] == ("0px" if active else f"{inset}px")
        assert after["gap"] == f"{xs}px"
        icon = (16, 20, 24)[i]
        assert row["dismiss"]["box"][2:] == [icon, icon if active else 0]
        if active:
            assert after["start"] == f"{m}px" and after["box"][2] > m
        else:
            assert after["overflow"] == "hidden" and after["box"][2:] == [0, 0]
    else:
        gap = (xxs, xxs, sn)[i]
        assert row["dismiss"] is None and row["gap"] == f"{gap}px"
        assert bool(before) == (kind in ("before", "both", "disabled"))
        assert bool(after) == (kind in ("after", "both", "disabled"))
        for side, content in (("start", before), ("end", after)):
            outer = (sn, mn, m)[i] if content else 0
            inner = gap if content else (s, m, m + sn)[i]
            assert row[side] == f"{outer}px" and editor[side] == f"{inner}px"
    parts = [p["box"] for p in (before, editor, after) if p and p["box"][2]]
    if row["direction"] == "rtl":
        parts.reverse()
    for left, right in zip(parts, parts[1:]):
        assert left[0] + left[2] + int(row["gap"][:-2]) == right[0]


def check_content_geometry(rows):
    """Check the archived USD/kg fixture independently of text advance and DPR."""
    cells = {r["name"]: r for r in rows}
    for i, size in enumerate(SIZES):
        prefix = cells[size + "-before"]["before"]["box"][2:]
        suffix = cells[size + "-after"]["after"]["box"][2:]
        icon = (16, 20, 24)[i]
        line = (16, 20, 22)[i]
        assert prefix[0] > 0 and suffix[0] > 0 and prefix[1] == suffix[1] == line
        for kind in KINDS:
            row = cells[size + "-" + kind]
            x, y, width, height = row["box"]
            rtl = row["direction"] == "rtl"
            visible = [row[key]["box"] for key in ("before", "input", "after")
                       if row[key] and row[key]["box"][2] > 0]
            if rtl:
                visible.reverse()
            left, right = ("end", "start") if rtl else ("start", "end")
            assert visible[0][0] == x + 1 + int(row[left][:-2]), row["name"]
            assert visible[-1][0] + visible[-1][2] == x + width - 1 - int(row[right][:-2]), row["name"]
            assert row["input"]["box"][3] == height - 2
            for _, top, w, h in visible:
                assert w > 0 and h > 0 and 2 * top + h == 2 * y + height, row["name"]
            if row["before"]:
                assert row["before"]["box"][2:] == ([icon, icon] if kind == "search" else prefix)
            if row["after"] and not row["dismiss"]:
                assert row["after"]["box"][2:] == suffix
            if row["focused"]:
                after = row["after"]
                ax, ay, aw, ah = after["box"]
                assert aw == int(after["start"][:-2]) + suffix[0] + int(after["gap"][:-2]) + icon
                assert ah == icon
                assert row["dismiss"]["box"] == [ax if rtl else ax + aw - icon, ay, icon, icon]


def verify(root):
    files = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            path = root / (key + ".json")
            files[path.name] = digest(path)
            data = json.loads(path.read_bytes())
            assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
            modes = [(m, f) for m in MODES for f in (None, *SIZES)] + [("restore", None)]
            previous = None
            for (mode, focus), state in zip(modes, data["states"], strict=True):
                name = f"{focus}-{mode}" if focus else mode
                assert state["mode"] == name
                actions = state["actions"]
                if previous is None:
                    assert actions == [{"pointerMove": [1, 1]}]
                else:
                    point = actions[0]["pointerMove"]
                    assert actions == [{"pointerMove": point}, {"pointerDown": point},
                                       {"pointerUp": point}, {"pointerMove": [1, 1]}]
                    if focus:
                        target, = [r for r in previous if r["name"] == focus + "-customSearch"]
                        x, y, w, h = target["input"]["box"]
                        assert point == [x + w / 2, y + h / 2]
                png = root / f"{key}-{name}.png"
                files[png.name] = digest(png)
                assert state["hashes"] == [files[png.name]] * 5
                with Image.open(png) as image:
                    assert image.size == (840 * scale, 432 * scale)
                expected = [(s, k) for s in SIZES for k in KINDS]
                for (size, kind), row in zip(expected, state["rows"], strict=True):
                    try:
                        check_row(row, size, kind, mode, focus)
                    except AssertionError as exc:
                        raise ValueError((key, name, size, kind)) from exc
                check_content_geometry(state["rows"])
                previous = state["rows"]
            first, last = data["states"][0], data["states"][-1]
            assert first["rows"] == last["rows"] and first["hashes"] == last["hashes"]
    return files


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    print(json.dumps(verify(parser.parse_args().reference), indent=2))
