"""Shared pixel regions for pinned context comparisons."""


def visible_crop(diff, rect):
    """Only pixels present in the screenshot contribute to a region's budget."""
    l, t, r, b = rect
    left, top = max(0, l), max(0, t)
    right, bottom = min(diff.width, r), min(diff.height, b)
    if left >= right or top >= bottom:
        raise ValueError(f"No visible pixels in {rect}")
    return diff.crop((left, top, right, bottom))


def frame_regions(out, shot, diff):
    folder = out / "diff"
    folder.mkdir(exist_ok=True)
    diff.save(folder / shot)
    return {"viewport": diff}


def add_context_box(regions, label, scale, edges):
    """Keep the original 3px result and also require the documented 4px margin."""
    _add_boxes(regions, label, scale, edges, (3, 4))


def add_context_margin(regions, label, scale, edges):
    """Add just the clipped 4px crop when a fixture has its own tighter checks."""
    _add_boxes(regions, label, scale, edges, (4,))


def context_bounds(size, scale, edges, pad):
    """Use the same visible margin for scoring and offline raster diagnostics."""
    left, top, right, bottom = edges
    x0, y0, x1, y1 = (
        round(v * scale) for v in (left - pad, top - pad, right + pad, bottom + pad)
    )
    if pad == 4:
        # A visible sliver of padding alone is not evidence of a visible control.
        l, t, r, b = (round(v * scale) for v in edges)
        if max(0, l) >= min(size[0], r) or max(0, t) >= min(size[1], b):
            raise ValueError(f"Region outside the screenshot: {edges}")
        # Don't dilute the 1% budget with padding outside the screenshot.
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(size[0], x1), min(size[1], y1)
    if x0 >= x1 or y0 >= y1:
        raise ValueError(f"Empty region at {edges}")
    return x0, y0, x1, y1


def _add_boxes(regions, label, scale, edges, margins):
    diff = regions["viewport"]
    for pad in margins:
        name = f"{label} +4px" if pad == 4 else label
        if name in regions:
            raise ValueError(f"Duplicate region {name!r}")
        regions[name] = diff.crop(context_bounds(diff.size, scale, edges, pad))
