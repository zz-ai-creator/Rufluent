"""Compare the authored slider boxes, ignoring paint-only range internals."""
from math import isfinite

from gallery_pixels import regions
from visual_matrix import static_template_order


def edges(box):
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    if not all(map(isfinite, (x, y, w, h))) or min(w, h) <= 0:
        raise ValueError("Invalid slider bounds")
    return x, y, x + w, y + h, w, h


def slider_parts(tree, labels):
    # The earlier fixture reserved a conditional, aria-hidden decoration
    # between the root and input. Generated ::after follows the rail.
    ordered = static_template_order(n for n in tree if n.get("template") is not None)
    nodes = {n["template"]: n for n in ordered}
    sliders = [n for n in ordered if n["role"] == "Slider"]
    if [n["label"] for n in sliders] != labels or len(set(labels)) != len(labels):
        raise ValueError("Unexpected slider instances")
    result = {}
    for node in sliders:
        index = node["template"]
        root = nodes.get(index - 1)
        if root is None or root["accessibilityHidden"]:
            root = nodes[index - 2]
        # Rail, segments, end, fill, ticks, tail, position, knob and rim.
        rail = [nodes[index + i] for i in range(1, 10)]
        if (root["type"] != "div" or root["accessibilityHidden"] or node["type"] != "input" or
                any(n["type"] != "div" or not n["accessibilityHidden"] for n in rail)):
            raise ValueError("Unexpected slider template")
        result[node["label"]] = dict(root=root, input=node, rail=rail[0], thumb=rail[7])
    return result


def compare_parts(tree, rows, scale, diff, zones, issues, frame):
    parts = slider_parts(tree, [r["label"] for r in rows])
    errors = {}
    crops = [dict(name="viewport", box=[0, 0, diff.width / scale, diff.height / scale])]
    for row in rows:
        label = row["label"]
        for kind, node in parts[label].items():
            name = label + "." + kind
            actual, expected = edges(node["layoutBounds"]), edges(row[kind])
            errors[name] = max(abs(a - b) for a, b in zip(actual, expected))
            if errors[name] > 1:
                issues.append([frame, name, "geometry", actual, expected])
            if kind in ("rail", "thumb"):
                x, y, _, _, w, h = expected
                probes = [[x + w / 2, y + h / 2]] if kind == "thumb" else []
                crops.append(dict(name=name, box=[x, y, w, h], probes=probes))
    zones.extend(crops)
    metrics = regions(dict(regions=crops, scale=scale), diff)
    for region in metrics:
        if region["flagged"]:
            issues.append([frame, region["name"], "pixels", region["over8"], region["flatPeak"]])
    return dict(geometry=errors, pixels=metrics)
