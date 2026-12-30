"""Check retained text rendering on either side of measured layer boundaries."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(description=__doc__)
for arg in ("cli", "renderer", "pixels"):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="nav-gap-")).resolve()
print(out, flush=True)
jobs = []
scales = [1, 1.5, 2]
gaps = [19, 20, 71, 72, 143, 144, 143]
for scale in scales:
    steps = [{"key": k} for k in ["Tab", "Enter"] + ["Tab"] * 6]
    for i, gap in enumerate(gaps):
        if i:
            steps.append({"key": "ArrowRight"})
        steps.extend([{"advanceMs": 600}, {"tree": True},
                      {"screenshot": (out / f"{scale}-{i}.png").as_posix()}])
    path = out / f"{scale}.json"
    path.write_text(json.dumps(steps))
    jobs.append(dict(id=str(scale), scale=scale, theme="light", scenario=str(path), motion="reduce"))
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([args.cli, "test", "-p", "rufluent-providers", "examples/providers/src/Gap.rv",
                       "--engine", "native", "--ruvis-path", args.renderer, "--matrix", matrix,
                       "--json"], capture_output=True)
(out / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
report = dict(cli=hashlib.sha256(args.cli.read_bytes()).hexdigest(), cases={}, issues=[])


def crop(image, scale, rect):
    x, y, w, h = rect
    return image.crop(tuple(round(v*scale) for v in (x+4, y+4, x+w-4, y+h-4)))


def colored(image):
    red, green, blue = image.split()
    return red.tobytes() != green.tobytes() or green.tobytes() != blue.tobytes()


for scale, case in zip(scales, data["cases"], strict=True):
    key = str(scale)
    result = case["result"]
    assert case["id"] == key and result["ok"] and result["behavior"] == "rust"
    assert not result["requiresVm"] and all(s["ok"] for s in result["steps"])
    assert len(result["steps"]) == 35
    states = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    ref = json.loads((args.pixels / f"{scale}.json").read_bytes())
    assert ref["version"] == "9.75.0" and ref["scale"] == scale
    frames = {r["gap"]: r for r in ref["data"]}
    samples = []
    for i, (gap, nodes) in enumerate(zip(gaps, states, strict=True)):
        assert [n["label"] for n in nodes if n["focused"]] == ["After"]
        native = Image.open(out / f"{key}-{i}.png").convert("RGB")
        assert native.size == (580*scale, 560*scale)
        row = {}
        for name, expected in [("Settings", [20, 180, 240, 28]), ("After", [20, 210+gap, 96, 32])]:
            node, = [n for n in nodes if n["role"] == "Button" and n["label"] == name]
            rect = [node["layoutBounds"][k] for k in ("x", "y", "width", "height")]
            assert rect == expected, (key, i, name, rect, expected)
            actual = crop(native, scale, rect)
            row[name] = colored(actual)
            if gap in frames:
                dims = frames[gap]["dims"]
                assert rect == (dims[:4] if name == "Settings" else dims[4:])
                image = Image.open(args.pixels / f"{key}-{gap}.png").convert("RGB")
                assert image.size == native.size
                reference = crop(image, scale, rect)
                if colored(reference) != colored(actual):
                    report["issues"].append([key, i, gap, name, colored(reference), colored(actual)])
        if gap >= 50:
            status, = [n for n in nodes if n["label"] == "Files expanded"]
            rect = [status["layoutBounds"][k] for k in ("x", "y", "width", "height")]
            if not colored(crop(native, scale, rect)):
                report["issues"].append([key, i, gap, "status"])
        samples.append(row)
    assert ImageChops.difference(Image.open(out / f"{key}-4.png").convert("RGB"),
                                 Image.open(out / f"{key}-6.png").convert("RGB")).getbbox() is None
    assert [gap for gap in gaps if gap in frames] == {1:[19,20], 1.5:[71,72], 2:[143,144,143]}[scale]
    report["cases"][key] = samples
    print(key, len(result["steps"]), len(report["issues"]))
(out / "report.json").write_text(json.dumps(report, indent=2))
raise SystemExit(int(bool(report["issues"])))
