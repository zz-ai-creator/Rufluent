"""Compare determinate and indeterminate progress with frozen Chrome frames."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

from gallery_pixels import regions
from visual_matrix import VisualMatrix


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def plan(matrix, theme, scale, motion):
    root = matrix.root
    key = f"{theme}-{scale}-{motion}"
    times = (0, 750, 1500, 2250, 3000)
    actions = json.loads(Path("examples/progress/test.json").read_bytes())
    for time in times:
        if time:
            actions.append({"advanceMs": 750})
        actions.append({"screenshot": (root / f"{key}-{time}.png").as_posix()})
    matrix.add(key, theme, scale, actions, motion)
    return key, scale, times, actions


def compare(matrix, data, key, scale, times, actions):
    root, reference, report = matrix.root, matrix.args.reference, matrix.report
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    steps = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(steps) == 9
    for time in times:
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (272 * scale, 196 * scale)
        diff = ImageChops.difference(web, native)
        diff.save(matrix.out / (sample + ".diff.png"))
        r, g, b = diff.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        outside = maximum.copy()
        zones = matrix.regions(source, scale, reference / (sample + ".json"), "/frames")
        zones.append(dict(name="viewport", box=[0, 0, web.width / scale, web.height / scale]))
        rows = report["cases"][sample] = []
        for step, row in zip(steps, meta["rows"], strict=True):
            sem = step["semantics"]
            assert sem["role"] == "ProgressBar" and sem["name"] == row["label"]
            assert not sem["focused"]
            for field in ("min", "max", "now"):
                actual = sem.get("value" + field.title())
                expected = None if row[field] is None else float(row[field])
                if actual != expected:
                    report["issues"].append([sample, row["label"], field, actual, expected])
            error = max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]),edges(row)))
            x,y,right,bottom = edges(row)
            zones.append(dict(name=row["label"], box=[x, y, right-x, bottom-y]))
            exact = maximum.crop(tuple(round(v * scale) for v in (x, y, right, bottom)))
            over = sum(exact.histogram()[9:])
            if over * 100 > exact.width * exact.height:
                report["issues"].append([sample, row["label"], "pixels", over])
            region = tuple(round(n * scale) for n in (x-4,y-4,right+4,bottom+4))
            area = maximum.crop(region)
            outside.paste(0,region)
            fraction = sum(area.histogram()[9:]) / (area.width * area.height)
            # Only determinate fills are flat. Check their interior and uncovered track.
            flat = []
            if row["now"] is not None:
                split = x + row["bar"]["width"]
                for start,end in [(x,split),(split,right)]:
                    if end-start >= 8:
                        flat.append(maximum.getpixel((round((start+end)*scale/2),int((y+bottom)*scale/2))))
            entry = dict(label=row["label"],edge=error,flatPeak=max(flat,default=None),
                         exact=sum(area.histogram()[1:]),peak=area.getextrema()[1],fraction=fraction)
            rows.append(entry)
            if error>1 or fraction>0.01 or max(flat,default=0)>1:
                report["issues"].append([sample,entry])
        if outside.getbbox():
            report["issues"].append([sample,"outside",sum(outside.histogram()[1:])])
        areas = regions(dict(regions=zones, scale=scale), maximum)
        report.setdefault("regions", {})[sample] = areas
        for area in areas:
            if area["flagged"]:
                report["issues"].append([sample, area["name"], "expanded", area["over8"]])
    print(key, len(actions), len(report["issues"]), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    matrix = VisualMatrix("progress")
    jobs = [plan(matrix, theme, scale, motion) for theme in ("light", "dark")
            for scale in (1, 2) for motion in ("no-preference", "reduce")]
    results = matrix.run()
    for job in jobs:
        compare(matrix, results[job[0]], *job)
    matrix.finish()
    print(matrix.report["issues"][:3])
    raise SystemExit(int(bool(matrix.report["issues"])))
