"""Score auxiliary controls from the same screenshot and tree as the primary controls."""
from pathlib import Path

from context_regions import visible_crop


def compare_helpers(report, source, state, trees, scale, diff, zones):
    fields = {"helper", "visible", "focused", "domEvents", "background"}
    if not fields.intersection(state):
        return
    if not fields.issubset(state):
        raise ValueError(f"Incomplete control observations for {source.name}")
    frame = source.stem
    nodes = trees[source.name]
    button, = [node for node in nodes if node["role"] == "Button"]
    log, = [node for node in nodes if (node.get("text") or "").startswith("Events ")]
    focus = [node["label"] for node in nodes if node["focused"]]
    expected = [] if state["focused"] is None else [state["focused"]]
    if focus != expected:
        report["issues"].append([frame, "focus", focus, expected])
    assert not button["disabled"] and not button["accessibilityHidden"]
    assert log["type"] == "span" and not log["accessibilityHidden"]
    total = sum(diff.histogram()[9:])
    metrics = report.setdefault("helpers", {})
    assert frame not in metrics
    metrics[frame] = {"over8": total}
    if total * 100 > diff.width * diff.height:
        report["issues"].append([frame, "viewport", total])
    def edges(box):
        return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]

    for key, node, text in (("helper", button, button["label"]), ("visible", log, log["text"])):
        web = state[key]
        if text != web["text"] or node["focused"] != web["focused"]:
            report["issues"].append([frame, key, "content or focus", text, node["focused"]])
        edge = max(abs(a-b) for a, b in zip(edges(node["layoutBounds"]), edges(web)))
        x, y, r, end = edges(web)
        tile = visible_crop(diff, tuple(round(v*scale) for v in (x-4, y-4, r+4, end+4)))
        count = sum(tile.histogram()[9:])
        probes = []
        if key == "helper":
            cx, cy = (x+r)/2, (y+end)/2
            probes = [(x, cy), (r-1/scale, cy), (cx, y), (cx, end-1/scale), (cx, y+5)]
        zones.append(dict(name=key, box=[x, y, r-x, end-y], probes=probes))
        flat = max((diff.getpixel((int(i*scale), int(j*scale))) for i, j in probes), default=0)
        metrics[frame][key] = dict(edge=edge, over8=count, flat=flat)
        if edge > 1 or flat > 1 or count * 100 > tile.width * tile.height:
            report["issues"].append([frame, key, edge, flat, count])


def shot_trees(actions, steps):
    result = {}
    for index, action in enumerate(actions):
        if "screenshot" in action:
            assert index and actions[index-1] == {"tree": True}
            name = Path(action["screenshot"]).name
            if name in result:
                raise ValueError(f"Duplicate screenshot {name}")
            result[name] = steps[index-1]["elements"]
    return result
