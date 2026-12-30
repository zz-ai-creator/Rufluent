"""Check avatar geometry, names, keyboard exclusion and rendered appearance."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from mask_matrix import MaskMatrix, execute, parser, validate_entry


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(matrix, key, scale, data, reference):
    root, report = matrix.root, matrix.report
    entries = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(entries) == 65
    meta = json.loads((reference / (key + ".json")).read_bytes())
    source = reference / (key + ".png")
    if key == "light-1":
        if matrix.legacy:
            payload = matrix.read("tree.json")
            validate_entry(payload, matrix.entry)
            nodes = payload["elements"]
        else:
            nodes = data["steps"][0]["elements"]
        assert [n["label"] for n in nodes if n["role"]] == [r["label"] for r in meta["rows"]]
        assert [n["label"] for n in nodes if n["type"]=="span"] == [
            r["text"] for r in meta["rows"] if r.get("text")]
        assert all(n["accessibilityHidden"] for n in nodes if n["type"]=="span")
    assert meta["version"] == "9.75.0"
    assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
    web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
    assert web.size == native.size == (896*scale,584*scale)
    diff = ImageChops.difference(web, native)
    diff.save(matrix.out / (key + ".diff.png"))
    r,g,b = diff.split()
    delta = ImageChops.lighter(ImageChops.lighter(r,g),b)
    outside = delta.copy()
    rows = report["cases"][key] = []
    for row, step in zip(meta["rows"],entries,strict=True):
        sem = step["semantics"]
        assert sem["role"] == "Image" and sem["name"] == row["label"]
        assert not sem["focused"] and not sem["accessibilityHidden"]
        error = max(abs(a-b) for a,b in zip(edges(row),edges(step["layoutBounds"])))
        x,y,right,bottom = edges(row)
        region = tuple(round(n*scale) for n in (x-4,y-4,right+4,bottom+4))
        area = delta.crop(region)
        outside.paste(0,region)
        fraction = sum(area.histogram()[9:])/(area.width*area.height)
        # Avoid antialiased band boundaries when comparing the flat interiors.
        points = []
        assert row["width"] > 0
        for j in range(1,8):
            for i in range(1,8):
                px = int((x+row["width"]*i/8)*scale)
                py = int((y+row["height"]*j/8)*scale)
                patch = web.crop((px-1,py-1,px+2,py+2))
                if all(lo==hi for lo,hi in patch.getextrema()):
                    points.append(delta.getpixel((px,py)))
        assert points
        peak = max(points,default=None)
        entry = dict(label=row["label"],edge=error,peak=area.getextrema()[1],exact=sum(area.histogram()[1:]),
                     flatPeak=peak,fraction=fraction)
        rows.append(entry)
        if error>1 or fraction>0.01 or (peak is not None and peak>1):
            report["issues"].append([key,entry])
    if outside.getbbox():
        report["issues"].append([key,"outside",sum(outside.histogram()[1:])])
    print(key, len(data["steps"]), len(report["issues"]), flush=True)


def main():
    p = parser(__doc__)
    args = p.parse_args()
    matrix = MaskMatrix("avatars", args)
    profiles = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            actions = json.loads(Path("examples/avatars/test.json").read_bytes())
            if key == "light-1" and not matrix.legacy:
                actions.insert(0, {"tree": True})
            actions.append({"screenshot": (matrix.root / (key + ".png")).as_posix()})
            matrix.add(key, theme, scale, actions)
            profiles[key] = scale
    for key, data in matrix.run().items():
        compare(matrix, key, profiles[key], data, args.reference)
    return matrix.finish()


if __name__ == "__main__":
    sys.exit(execute(main))
