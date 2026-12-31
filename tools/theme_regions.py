"""Compare settled control colors with fixed per-area and full-viewport gates."""
from PIL import Image, ImageChops

from gallery_pixels import regions
from helper_controls import shot_trees


def edges(box):
    x, y, w, h = box
    assert w > 0 and h > 0
    return x, y, x + w, y + h, w, h


def exact_pixels(diff, scale, box):
    x, y, w, h = box
    rect = tuple(round(v * scale) for v in (x, y, x+w, y+h))
    crop = diff.crop(rect)
    over = sum(crop.histogram()[9:])
    return [over, crop.getextrema()[1]], over * 100 > crop.width * crop.height


def score(matrix, result, key, scale, source, actions, frames, *, size, find_parts, probes,
          extra_regions=None, transformed=(), margin_probes=None, pixel_parts=None):
    steps = result["steps"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(steps) == len(actions) and all(s["ok"] for s in steps)
    trees = shot_trees(actions, steps)
    issues = matrix.report["issues"]
    case = matrix.report["cases"][key] = {}
    for i, (web, rows) in (frames.items() if isinstance(frames, dict) else enumerate(frames)):
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            assert a.size == b.size == tuple(v * scale for v in size)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(r, ImageChops.lighter(g, b))
        zones = matrix.regions(web, scale, source, f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, *size]))
        metrics = case[web.name] = dict(layout={}, exact={})
        parts = find_parts(trees[web.name])
        for row in rows:
            name = row["name"]
            # getBoundingClientRect includes CSS transforms, layoutBounds does not.
            field = "bounds" if name in transformed else "layoutBounds"
            actual = parts[name][field]
            native = edges([actual[k] for k in ("x", "y", "width", "height")])
            dx = max(abs(a-b) for a, b in zip(native, edges(row["box"])))
            metric = "draw" if field == "bounds" else "layout"
            metrics.setdefault(metric, {})[name] = dx
            if dx > 1:
                issues.append([web.stem, name, metric, dx])
            zones.append(dict(name=name, box=row["box"], probes=probes(row)))
            if margin_probes:
                zones[-1]["marginProbes"] = margin_probes(row)
            values, flagged = exact_pixels(diff, scale, row["box"])
            metrics["exact"][name] = values
            if flagged:
                issues.append([web.stem, name, "pixels", values[0]])
        if pixel_parts:
            for zone in pixel_parts(rows):
                name = zone["name"]
                if name in metrics["exact"]:
                    raise ValueError(f"Duplicate pixel area {name}")
                zones.append(zone)
                values, flagged = exact_pixels(diff, scale, zone["box"])
                metrics["exact"][name] = values
                if flagged:
                    issues.append([web.stem, name, "pixels", values[0]])
        if extra_regions:
            zones.extend(extra_regions(rows))
        metrics["expanded"] = regions(dict(regions=zones, scale=scale), diff)
        for area in metrics["expanded"]:
            if area["flagged"]:
                issues.append([web.stem, area["name"], "expanded", area["over8"], area["flatPeak"]])
