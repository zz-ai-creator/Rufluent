"""Shared pixel regions for pinned context comparisons."""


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


def _add_boxes(regions, label, scale, edges, margins):
    diff = regions["viewport"]
    left, top, right, bottom = edges
    for pad in margins:
        name = f"{label} +4px" if pad == 4 else label
        if name in regions:
            raise ValueError(f"Duplicate region {name!r}")
        x0, y0, x1, y1 = (
            round(v * scale) for v in (left - pad, top - pad, right + pad, bottom + pad)
        )
        if pad == 4:
            # Don't dilute the 1% budget with padding outside the screenshot.
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(diff.width, x1), min(diff.height, y1)
        if x0 >= x1 or y0 >= y1:
            raise ValueError(f"Empty region {name!r} at {edges}")
        regions[name] = diff.crop((x0, y0, x1, y1))
