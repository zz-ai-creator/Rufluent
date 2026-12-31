"""Replay the stable FluentProvider recordings and retain strict differences."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import ruvis_pin
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="themes-")).resolve()
print(out, flush=True)
entry = Path("examples/themes/src/App.rv")
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def edges(r):
    return r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / (key + ".json")).read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    expected = [None,[225,216],[322,72],[64,456],[64,456]]
    assert [s["focus"] for s in states] == [None,"Open T4","Save T1","Change","Change"]
    assert [s["action"] for s in states] == expected
    metrics = report["cases"][key] = {"steps": 0, "boxes": 0, "maxEdge": 0, "regions": {}}
    actions, checks = [], []
    for i, state in enumerate(states):
        shot = state["shot"]
        assert state["frames"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        if state["action"]:
            actions.append({"clickAt":state["action"]})
        actions.extend([{"advanceMs": 300}, {"assertFocused": state["focus"]}])
        buttons = [r for r in state["boxes"] if r["part"] == "button"]
        assert len(buttons) == 28
        for row in buttons:
            label = row["text"]
            checks.append((len(actions), i, "Button", label, row))
            actions.append({"inspect": {"label": label, "role": "Button"}})
        actions.append({"screenshot": (out / shot).as_posix()})
    scenario = out / f"{key}.json"
    scenario.write_text(json.dumps(actions, indent=2))
    job = dict(id=key, theme=theme, scale=scale, motion="reduce", scenario=str(scenario))
    return job, (states, actions, checks)


def compare(job, inputs, data):
    key, scale = job["id"], job["scale"]
    states, actions, checks = inputs
    metrics = report["cases"][key]
    assert data["ok"], data["diagnostics"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(actions) and all(s["ok"] for s in data["steps"])
    metrics["steps"] = len(actions)
    for idx, i, role, label, row in checks:
        step = data["steps"][idx]
        sem = step["semantics"]
        assert (sem["role"], sem["name"], sem["accessibilityHidden"]) == (role, label, False)
        assert sem["disabled"] == row["disabled"]
        delta = max(abs(a-b) for a, b in zip(edges(row), edges(step["layoutBounds"])))
        metrics["boxes"] += 1
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        if delta > 1:
            report["issues"].append([key, i, label, "geometry", delta])
    for i, state in enumerate(states):
        shot = state["shot"]
        with Image.open(reference / shot) as a, Image.open(out / shot) as b:
            w,h = 560,480
            assert a.size == b.size == (w*scale, h*scale)
            red, green, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        results = metrics["regions"][i] = {}
        boxes = [{"part":"viewport","x":0,"y":0,"width":w,"height":h}, *state["boxes"]]
        for j,row in enumerate(boxes):
            name = f'{j}-{row["part"]}'
            x,y,r,bottom = edges(row)
            if row["part"] in ("row","swatch","button"):
                for u,v in [(x+6,y+6)]:
                    error = diff.getpixel((int(u*scale),int(v*scale)))
                    if error > 1:
                        report["issues"].append([key,i,name,"flat",error])
            for pad in ([0,4] if row["part"] == "button" else [0]):
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, r, bottom), pad))
                over = sum(crop.histogram()[9:])
                assert crop.width and crop.height
                label = f"{name}+{pad}"
                results[label] = [over, crop.getextrema()[1]]
                if over > crop.width*crop.height*.01:
                    report["issues"].append([key,i,label,"pixels",over])
    for folder in (reference, out):
        with Image.open(folder / states[0]["shot"]) as a, Image.open(folder / states[-1]["shot"]) as b:
            region = (0,384*scale,560*scale,432*scale)
            if a.convert("RGB").crop(region).tobytes() != b.convert("RGB").crop(region).tobytes():
                report["issues"].append([key,"restore",folder.name])
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)


batch = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
matrix = out / "matrix.json"
matrix.write_text(json.dumps([job for job, _ in batch], indent=2))
proc = ruvis_pin.run_matrix(cli, renderer, "rufluent-themes", matrix, out / "matrix.trace.json", entry)
data = json.loads(proc.stdout)
assert not proc.returncode and data["ok"], data.get("diagnostics", out)
for (job, inputs), case in zip(batch, data["cases"], strict=True):
    assert case["id"] == job["id"] and case["exitCode"] == 0
    compare(job, inputs, case["result"])
sys.exit(int(bool(report["issues"])))
