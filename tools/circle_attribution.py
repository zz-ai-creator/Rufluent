"""Locate original avatar and swatch failures against full-raster diagnostics. No waivers."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from partial_raster import PROFILES, frame, has_margins, measure_group, read_probe, rect, regions


def circles(state, scale):
    if "groups" in state:
        items = ((g["name"] + "/" + a["name"], a["avatar"])
                 for g in state["groups"] for a in g["items"])
    else:
        items = ((b["name"], b) for b in state["boxes"] if b["cls"] == "fui-ColorSwatch")
    for name, box in items:
        x, y, w, h = rect(box)
        if box["radius"] == "10000px" and w == h and w > 0:
            yield name, (x + w / 2) * scale, (y + h / 2) * scale, w * scale / 2


def distance(a, b):
    return max(abs(v - w) for v, w in zip(a, b, strict=True))


def classify(x, y, ordinary, full, native, disks):
    if distance(ordinary, native) <= 8:
        return None
    web = distance(ordinary, full) > 8
    engine = distance(native, full) > 8
    kind = ("both" if engine else "web") if web else ("native" if engine else "combined")
    edges = [name for name, cx, cy, radius in disks
             if abs(math.hypot(x + .5 - cx, y + .5 - cy) - radius) <= 1]
    return dict(x=x, y=y, ordinary=ordinary, full=full, native=native, kind=kind, edges=edges)


def audit(entry):
    web, native = Path(entry["reference"]), Path(entry["native"])
    data = (native / "report.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["reportSha256"]:
        raise ValueError("Native report changed")
    report = json.loads(data)
    controls = [Path(p["path"]) for p in entry["probes"]]
    full, = [p for p in controls if json.loads((p / "light-1.json").read_bytes())["probe"] == "disable-partial-raster"]
    expanded = has_margins(report["cases"])
    shots, found = {}, []
    for key in PROFILES:
        case = report["cases"][key]
        rows = measure_group(web, native, [full], key, case, {}, expanded)[full]
        ordinary = json.loads((web / f"{key}.json").read_bytes())
        probe = read_probe(full, key, ordinary)
        if probe["probe"] != "disable-partial-raster":
            raise ValueError(key)
        for i, row in enumerate(rows):
            failed = {k: v["ordinary"]["over8"] for k, v in row["regions"].items()
                      if v["ordinary"]["over8"] > v["limit"]}
            if not failed:
                continue
            name = f"{key}-{i}.png"
            state = ordinary["states"][i]
            a = frame(web / name, state["hashes"])
            b = frame(full / name, probe["states"][i]["hashes"])
            n = frame(native / name)
            scale = int(key[-1])
            disks = list(circles(state, scale))
            boxes = dict(regions(state, scale, a.size, expanded))
            points = {}
            for label, count in failed.items():
                found.append([key, i, label, "pixels", count])
                left, top, right, bottom = boxes[label] or (0, 0, *a.size)
                actual = 0
                for y in range(top, bottom):
                    for x in range(left, right):
                        xy = x, y
                        point = classify(x, y, a.getpixel(xy), b.getpixel(xy), n.getpixel(xy), disks)
                        if point is not None:
                            actual += 1
                            points.setdefault(xy, dict(point, labels=[]))["labels"].append(label)
                if actual != count:
                    raise ValueError((name, label, actual, count))
            shots[name] = list(points.values())
    if sorted(found) != sorted(report["issues"]):
        raise ValueError("Original failures did not reproduce")
    counts = Counter((p["kind"] + ("Edge" if p["edges"] else "Other")) for ps in shots.values() for p in ps)
    return dict(report=entry["reportSha256"], failures=len(found), counts=counts, shots=shots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch_report", type=Path)
    batch = json.loads(parser.parse_args().batch_report.read_bytes())
    if not batch["groups"]:
        raise ValueError("No input groups")
    print(json.dumps([audit(entry) for entry in batch["groups"]], indent=2))
