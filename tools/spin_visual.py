"""Measure resting SpinButton pixels from the exact executables used for interaction checks."""
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops

from evidence import digest


def compare(web, native, rows, scale):
    if web.size != native.size or web.size != (288 * scale, 432 * scale):
        raise ValueError("Unexpected image size")
    diff = ImageChops.difference(web, native)
    counts = dict(outside=0, corners=0, editor=0, arrows=0, border=0, fill=0)
    samples = []
    for y in range(web.height):
        row = rows[y // (48 * scale)]
        box = row["box"]
        left, top = box["x"] * scale, box["y"] * scale
        right, bottom = left + box["width"] * scale, top + box["height"] * scale
        for x in range(web.width):
            if diff.getpixel((x, y)) == (0, 0, 0):
                continue
            dx, dy = min(x-left, right-1-x), min(y-top, bottom-1-y)
            if min(dx, dy) < 0:
                area = "outside"
            elif max(dx, dy) < 4 * scale:
                area = "corners"
            elif min(dx, dy) < scale:
                area = "border"
            elif x >= row["buttons"][0]["box"]["x"] * scale:
                area = "arrows"
            elif x < (row["editor"]["x"] + 36) * scale:
                area = "editor"
            else:
                area = "fill"
            counts[area] += 1
            if area in ("outside", "border", "fill") and len(samples) < 10:
                samples.append([x, y, web.getpixel((x, y)), native.getpixel((x, y))])
    return diff, counts, samples


def main():
    root = Path(".local/spin-checks")
    reference = Path("catalog/spin-button-react.json")
    native = Path("catalog/spin-button-native.json")
    measured = json.loads(native.read_bytes())
    for path, expected in measured["sources"].items():
        if digest(Path(path)) != expected:
            raise ValueError("Stale interaction evidence " + path)
    report = dict(sources={str(p.as_posix()):digest(p) for p in
                          (reference, native, Path("tools/spin_visual.py"))}, cases={})
    for key, case in json.loads(reference.read_bytes())["cases"].items():
        theme, scale = key.split("-")
        web = Path(".local/m10/spin-button") / (key + ".png")
        if case["hashes"] != [digest(web)] * 5:
            raise ValueError("Unstable browser reference " + key)
        for engine in ("quickjs", "v8"):
            name = engine + "-" + key
            data = json.loads((root / (name + "-result.json")).read_bytes())
            binary = Path(data["executable"])
            if data["engine"] != engine or digest(binary) != measured["cases"][name]["binary"]:
                raise ValueError("Changed executable " + name)
            out = root / (name + ".png")
            out.unlink(missing_ok=True)
            opts = dict(command="render", theme=theme, scale=int(scale), output=str(out))
            subprocess.run([str(binary), json.dumps(opts)], capture_output=True, check=True, timeout=45)
            diff, counts, samples = compare(Image.open(web).convert("RGB"), Image.open(out).convert("RGB"),
                                            case["rows"], int(scale))
            diff.save(root / (name + "-diff.png"))
            report["cases"][name] = dict(rgbDifferences=counts, samples=samples,
                                          native=digest(out), web=digest(web))
            print(name, counts)
    Path("catalog/spin-button-pixels.json").write_bytes((json.dumps(report, indent=2)+"\n").encode())
    return int(any(sum(r["rgbDifferences"].values()) for r in report["cases"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
