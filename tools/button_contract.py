"""Compare public RButton geometry, accessibility and keyboard events with Fluent Button."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageChops
from evidence import digest


def regions(delta, rows, scale):
    """Count all mismatches by physical region without exempting any pixels."""
    def bounds(rect):
        return tuple(round(value * scale) for value in (
            rect["x"], rect["y"], rect["x"] + rect["width"], rect["y"] + rect["height"]))

    counts = {}
    total = 0
    for row in rows:
        left, top, right, bottom = bounds(row["box"])
        radius = round(row["radius"] * scale)
        icon = bounds(row["icon"]) if row["icon"] else None
        sample = {"corner": 0, "icon": 0, "body": 0}
        for y in range(top, bottom):
            for x in range(left, right):
                if not any(delta.getpixel((x, y))):
                    continue
                total += 1
                if min(x-left, right-1-x) < radius and min(y-top, bottom-1-y) < radius:
                    sample["corner"] += 1
                elif icon and icon[0] <= x < icon[2] and icon[1] <= y < icon[3]:
                    sample["icon"] += 1
                else:
                    sample["body"] += 1
        counts[row["name"]] = sample
    red, green, blue = delta.split()
    union = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    pixels = delta.width * delta.height - union.histogram()[0]
    assert total <= pixels
    return {"pixels": pixels, "outside": pixels - total, "rows": counts}


def compare(cli, renderer, engine, key):
    theme, scale = key.split("-")
    app = Path("examples/button")
    out = Path("target/button-contract-" + engine)
    out.mkdir(parents=True, exist_ok=True)
    web = Path("target/button-contract-web")
    report = json.loads((web / "reference.json").read_bytes())
    assert report["version"] == "9.75.0"
    case = report["cases"][key]
    rows = case["rows"]
    reference = web / (key + ".png")
    assert len(rows) == 11 and case["hashes"] == [digest(reference)]*5
    for name in ("lib.rs", "Contract.ruvue", "Chevron.ruvue"):
        shutil.copyfile(app / name, out / name)
    manifest = out / "Cargo.toml"
    manifest.write_bytes((app / "Cargo.toml").read_bytes().replace(b"App.ruvue", b"Contract.ruvue"))
    png = out / (key + ".png")
    steps = [{"inspect": row["name"]} for row in rows] + [{"screenshot": png.as_posix()}]
    for event in case["trace"]:
        steps.extend([{"key": event["key"]}, {"assertFocused": event["focus"]}])
    scenario = out / (key + "-steps.json")
    scenario.write_bytes(json.dumps(steps).encode())
    cmd = [cli, "test", "--manifest-path", str(manifest), "--engine", engine,
           "--ruvis-path", renderer, "--theme", theme, "--scale", scale,
           "--scenario", str(scenario), "--json"]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    (out / (key + ".json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != engine:
        raise ValueError(data["diagnostics"])
    trace = data["steps"]
    assert len(trace) == len(steps) and all(step["ok"] for step in trace)
    issues = []
    for row, item in zip(rows, trace[:len(rows)], strict=True):
        sem = item["semantics"]
        locked = row["disabled"] or row["ariaDisabled"] == "true"
        if (sem["role"] != "Button" or sem["name"] != row["name"] or sem["disabled"] != locked
                or sem["accessibilityHidden"]):
            issues.append([row["name"], "semantics", sem])
        box, expected = item["bounds"], row["box"]
        for axis, length in (("x", "width"), ("y", "height")):
            start = box[axis] - expected[axis]
            end = start + box[length] - expected[length]
            if max(abs(start), abs(end)) > 1:
                issues.append([row["name"], axis, start, end])
    actual = [(e["name"], e["args"]) for e in data["events"]]
    wanted = [("pressed", [label]) for label in case["trace"][-1]["events"]]
    if actual != wanted:
        issues.append(["activation", actual, wanted])
    expected, native = [Image.open(p).convert("RGB") for p in (reference, png)]
    assert expected.size == native.size
    delta = ImageChops.difference(expected, native)
    report = regions(delta, rows, int(scale))
    (out / (key + "-regions.json")).write_bytes(json.dumps(report, indent=2).encode())
    if delta.getbbox():
        delta.save(out / (key + "-difference.png"))
        issues.append(["pixels", delta.getbbox()])
    (out / (key + "-issues.json")).write_bytes(json.dumps(issues).encode())
    print(engine, key, len(trace), issues)
    return bool(issues)


if __name__ == "__main__":
    sys.exit(compare(*sys.argv[1:]))
