"""Validate Card reference coverage and recompute geometry from both measurements."""
from pathlib import Path
import json

PARTS = {"cards":[1,4,6,7], "headers":[2,5,8], "footer":[3], "preview":[9], "logo":[10]}
STATES = {"light-1","light-2","dark-1","dark-2"}


def reference_boxes(case):
    boxes = {}
    for group, indexes in PARTS.items():
        for part, target in zip(indexes, case["boxes"][group], strict=True):
            boxes[f"part-{part}"] = target
    content = case["boxes"]["content"]
    if set(content) != {"Report","Updated","Open","Save","Print","Share","Summary","Read",
                        "Details","Edit","Pin","Files","Drafts"}:
        raise ValueError("Missing Card content")
    boxes.update(content)
    return boxes


def edges(box):
    return (box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"])


def geometry(case, boxes):
    targets = reference_boxes(case)
    if set(boxes) != set(targets):
        raise ValueError("Incomplete Card layout")
    errors = {}
    for label, target in targets.items():
        delta = max(abs(x-y) for x,y in zip(edges(target),edges(boxes[label])))
        if delta > 1:
            errors[label] = delta
    return errors


def reference():
    data = json.loads(Path("target/cards-react.json").read_bytes())
    if set(data["cases"]) != STATES or data["version"]!="9.75.0":
        raise ValueError("Wrong Card reference")
    for case in data["cases"].values():
        if len(case["hashes"]) != 5 or len(set(case["hashes"])) != 1:
            raise ValueError("Unstable Card reference")
        reference_boxes(case)
        trace = case["trace"]
        if [r["focus"] for r in trace] != [
            "Open","Open","Save","Save","Print","Share","Read","Edit","Pin","Edit","Edit"
        ] or trace[-1]["actions"] != ["Open","Save","Edit"]:
            raise ValueError("Unexpected Card actions")
    return data
