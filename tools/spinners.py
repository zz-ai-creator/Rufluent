"""Compare spinner masks and labels with frozen Chrome frames."""
import hashlib
import json
from pathlib import Path
import ruvis_pin
import sys

from PIL import Image, ImageChops

from gallery_pixels import regions
from mask_matrix import MaskMatrix, execute, parser, validate
from visual_matrix import digest


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def scenario(matrix, theme, scale, motion, intermediate):
    key = f"{theme}-{scale}-{motion}"
    quarter = 450 if motion == "reduce" else 375
    times = [(quarter * n + 1) // 2 for n in (1, 3, 5, 7)] if intermediate else range(0, quarter * 5, quarter)
    actions = json.loads(Path("examples/spinners/test.json").read_bytes())
    previous = 0
    for time in times:
        if time:
            actions.append({"advanceMs": time - previous})
        previous = time
        actions.append({"screenshot": (matrix.root / f"{key}-{time}.png").as_posix()})
    return key, times, actions


def compare(matrix, key, times, scale, data, reference, expanded):
    root, report = matrix.root, matrix.report
    steps = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(steps) == 16
    for time in times:
        sample = f"{key}-{time}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (400 * scale, 672 * scale)
        diff = ImageChops.difference(web, native)
        diff.save(matrix.out / (sample + ".diff.png"))
        r, g, b = diff.split()
        maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
        outside = maximum.copy()
        zones = matrix.regions(source, scale, source.with_suffix(".json"), "/frames")
        zones.append(dict(name="viewport", box=[0, 0, web.width / scale, web.height / scale]))
        rows = report["cases"][sample] = []
        for step, row in zip(steps, meta["rows"], strict=True):
            sem = step["semantics"]
            assert sem["role"] == "ProgressBar" and sem["name"] == row["label"], sem
            assert sem["labelledBy"] and not sem["accessibilityHidden"] and not sem["focused"]
            assert [sem.get("value" + field) for field in ("Min", "Max", "Now")] == row["values"] == [None] * 3
            error = max(abs(a-b) for a, b in zip(edges(step["layoutBounds"]), edges(row["root"])))
            entry = {"label": row["label"], "maxEdge": error}
            if error > 1:
                report["issues"].append([sample, row["label"], "layout", error])
            for part in ("title", "ring"):
                bounds = edges(row[part])
                if part == "ring":
                    # A rotated square's DOM bounds expand. The circular mask does not.
                    x, y, right, bottom = bounds
                    cx, cy, radius = (x + right) / 2, (y + bottom) / 2, row["diameter"] / 2
                    bounds = cx - radius, cy - radius, cx + radius, cy + radius
                left, top, right, bottom = bounds
                zones.append(dict(name=f"{row['label']}.{part}",
                                  box=[left, top, right-left, bottom-top]))
                rect = tuple(round(n * scale) for n in bounds)
                region = maximum.crop(rect)
                outside.paste(0, rect)
                hist = region.histogram()
                over = sum(hist[9:])
                entry[part] = [sum(hist[1:]), over, region.getextrema()[1]]
                if over > region.width * region.height * .01:
                    report["issues"].append([sample, row["label"], part, over])
            rows.append(entry)
        if outside.getextrema()[1] > 1:
            report["issues"].append([sample, "outside", sum(outside.histogram()[2:])])
        expanded[sample] = regions(dict(regions=zones, scale=scale), maximum)
    print(key, len(data["steps"]), len(report["issues"]), flush=True)


def check_delay(matrix):
    # Delay.rv is a separate entry with its own trace. Run once for both clocks.
    scenario = Path("examples/spinners/delay.json")
    entry = Path("examples/spinners/src/Delay.rv")
    trace = matrix.root / "delay.trace.json"
    if not matrix.replay:
        result = ruvis_pin.run_native(matrix.renderer, trace, [
            matrix.cli, "test", "-p", "rufluent-spinners", entry, "--scenario", scenario,
        ])
        (matrix.out / "delay.stderr").write_bytes(result.stderr)
        if result.returncode:
            raise RuntimeError(f"Delay test failed. See {matrix.out}")
    if not matrix.legacy:
        stamp = {p.name: digest(p) for p in (entry, scenario, trace)}
        pin = trace.with_suffix(".pin.json")
        if pin.exists():
            ruvis_pin.check_record(pin, trace)
            stamp[pin.name] = digest(pin)
        if matrix.replay and stamp != matrix.read("delay.capture.json"):
            raise ValueError("Delay scenario, entry or trace changed")
        (matrix.out / "delay.capture.json").write_text(json.dumps(stamp, indent=2), encoding="utf8")
    data = matrix.read("delay.trace.json")
    validate(data, entry, json.loads(scenario.read_bytes()))
    steps = data["steps"]
    assert len(steps) == len(json.loads(scenario.read_bytes())) and all(step["ok"] for step in steps)
    checking, saving = [step["semantics"] for step in steps if step["action"] == "inspect"]
    assert checking["name"] == "Checking" and checking["labelledBy"] is None
    assert saving["name"] == "Saving" and saving["labelledBy"]
    for sem in (checking, saving):
        assert sem["role"] == "ProgressBar" and not sem["accessibilityHidden"] and not sem["focused"]
        assert all(sem.get(k) is None for k in ("valueMin", "valueMax", "valueNow"))
    matrix.report["delaySteps"] = len(steps)


def finish(matrix, expanded):
    # Preserve the historical report for an exact replay comparison.
    # Score every padded area separately, including on an offline replay.
    if not expanded or set(expanded) != set(matrix.report["cases"]):
        raise ValueError("Incomplete spinner region inventory")
    for sample, rows in matrix.report["cases"].items():
        if len(rows) != 16 or len(expanded[sample]) != 1 + 2 * len(rows):
            raise ValueError(f"Missing spinner regions for {sample}")
    original = matrix.finish()
    path = matrix.out / "expanded.json"
    path.write_text(json.dumps(expanded, indent=2), encoding="utf8")
    if matrix.replay and (matrix.root / path.name).exists() and matrix.read(path.name) != expanded:
        raise ValueError("Expanded areas differ from the archived score")
    failures = [(key, a["name"], a["over8"]) for key, areas in expanded.items()
                for a in areas if a["flagged"]]
    if failures:
        print("Expanded region failures", len(failures), failures[:3])
    return original or int(bool(failures))


def main():
    p = parser(__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--intermediate", action="store_true")
    group.add_argument("--with-intermediate", type=Path, metavar="REFERENCE")
    args = p.parse_args()
    if args.legacy and args.with_intermediate:
        p.error("Older captures have separate standard and intermediate directories")
    matrix = MaskMatrix("spinners", args)
    check_delay(matrix)
    clocks = [(args.intermediate, args.reference)]
    if args.with_intermediate:
        clocks.append((True, args.with_intermediate))
    profiles = {}
    for mid, reference in clocks:
        for theme in ("light", "dark"):
            for scale in (1, 2):
                for motion in ("no-preference", "reduce"):
                    key, times, actions = scenario(matrix, theme, scale, motion, mid)
                    name = key + "-mid" if mid and args.with_intermediate else key
                    matrix.add(name, theme, scale, actions, motion)
                    profiles[name] = key, times, scale, reference
    expanded = {}
    for name, data in matrix.run().items():
        key, times, scale, reference = profiles[name]
        compare(matrix, key, times, scale, data, reference, expanded)
    return finish(matrix, expanded)


if __name__ == "__main__":
    sys.exit(execute(main))
