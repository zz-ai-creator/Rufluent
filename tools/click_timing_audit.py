"""Compare two saved Rust captures differing only by inter-click waits.

This is a diagnostic. The two original acceptance reports remain independent.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


def read(path):
    return json.loads(path.read_bytes())


def recorded_case(root, key):
    """Bind per-profile steps to their original batch and recorded executable."""
    pin = root / "ruvis-pin.json"
    if pin.exists():
        paths = [p for p in (root / "trace.json", root / "matrix.trace.json") if p.exists()]
        path, = paths
    else:
        path = root / (key.split("-")[0] + ".trace.json")
        pin = path.with_suffix(".pin.json")
    receipt = read(pin)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != receipt["trace"]:
        raise ValueError(f"Batch digest mismatch: {path}")
    batch = json.loads(raw)
    case, = [c for c in batch["cases"] if c["id"] == key]
    if not batch["ok"] or case["exitCode"]:
        raise ValueError(f"Failed batch or case: {path}/{key}")
    trace = case["result"]
    single = root / f"{key}.trace.json"
    if single.exists() and read(single) != trace:
        raise ValueError(f"Per-profile trace differs from batch: {single}")
    host = receipt["hosts"][trace["executable"]]
    if host["executable"] != trace["executable"] or host["revision"] != receipt["revision"] or not host["sha256"]:
        raise ValueError(f"Host identity mismatch: {path}/{key}")
    return trace, host


def steps(root, key):
    actions = read(root / f"{key}.json")
    trace, host = recorded_case(root, key)
    if not trace["ok"] or trace["behavior"] != "rust" or trace["requiresVm"]:
        raise ValueError(f"Invalid native trace {root}/{key}")
    records = []
    for action, result in zip(actions, trace["steps"], strict=True):
        if list(action) != [result["action"]] or not result["ok"]:
            raise ValueError(f"Action mismatch {root}/{key}")
        if "screenshot" in action:
            action = {"screenshot": Path(action["screenshot"]).name}
        records.append((action, result))
    return host, records


def align(original, spaced):
    indices = []
    kept = []
    for index, (action, result) in enumerate(spaced):
        if action == {"advanceMs": 5001}:
            if not kept or index + 1 == len(spaced):
                raise ValueError("Unexpected leading or trailing delay")
            following = spaced[index + 1][0]
            if "pointerMove" in following:
                if index + 2 >= len(spaced) or spaced[index + 2][0] != {"pointerDown": following["pointerMove"]}:
                    raise ValueError("Expected a press at the moved pointer")
            elif not following.keys() & {"clickAt", "pointerDown"}:
                raise ValueError("Expected a pointer action after the delay")
            if not any(op.keys() & {"clickAt", "pointerUp"} for op, _ in kept):
                raise ValueError("No previous click")
            indices.append(index)
        else:
            kept.append((action, result))
    if not indices or original != kept:
        raise ValueError("Expected identical actions and step results apart from inserted waits")
    return indices


def compare(original, spaced):
    reports = [read(p / "report.json") for p in (original, spaced)]
    if (reports[0]["cli"] != reports[1]["cli"]
            or reports[0]["cases"].keys() != reports[1]["cases"].keys()):
        raise ValueError("Different CLI or cases")
    result = {}
    keys = sorted({"-".join(case.split("-")[:2]) for case in reports[0]["cases"]})
    if keys != ["dark-1", "dark-2", "light-1", "light-2"]:
        raise ValueError("Expected both themes and both scales")
    for key in keys:
        host, a = steps(original, key)
        other, b = steps(spaced, key)
        if not host or host != other:
            raise ValueError(f"Different recorded hosts for {key}")
        waits = align(a, b)
        shots = [op["screenshot"] for op, _ in a if "screenshot" in op]
        if not shots or len(set(shots)) != len(shots):
            raise ValueError(f"Missing or duplicated captures for {key}")
        changed = {}
        for name in shots:
            with Image.open(original / name) as x, Image.open(spaced / name) as y:
                if x.size != y.size:
                    raise ValueError(f"Size mismatch for {name}")
                r, g, blue = ImageChops.difference(x.convert("RGB"), y.convert("RGB")).split()
            delta = ImageChops.lighter(r, ImageChops.lighter(g, blue))
            if delta.getbbox():
                changed[name] = {"box": delta.getbbox(), "over8": sum(delta.histogram()[9:]),
                                 "peak": delta.getextrema()[1]}
        result[key] = dict(host=host["executable"], sha256=host["sha256"], waits=waits,
                           steps=len(a), frames=len(shots), changed=changed)
    return dict(issues=[len(r["issues"]) for r in reports], cases=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("spaced", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.original, args.spaced), indent=2))
