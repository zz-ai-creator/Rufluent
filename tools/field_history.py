"""Reuse each captured frame for field geometry, log and full-page checks."""
from gallery_regions import collect


def score(matrix, reference, key, scale, source, pointer, state, diff):
    zones = matrix.regions(source, scale, reference / f"{key}.json", pointer)
    boxes, skipped = collect(state, *diff.size, scale)
    assert not skipped and len(boxes) >= len(state["rows"])
    zones.extend(boxes)
    if "history" not in state:
        return
    history = state["history"]
    x, y = history["x"], history["y"]
    right, bottom = x + history["width"], y + history["height"]
    assert 0 <= x < right <= diff.width / scale and 0 <= y < bottom <= diff.height / scale
    text = diff.crop(tuple(round(v * scale) for v in (x, y, right, bottom)))
    for area, image in (("history", text), ("frame", diff)):
        count = sum(image.histogram()[9:])
        if count * 100 > image.width * image.height:
            matrix.report["issues"].append([key, source.name, area, "pixels", count])
