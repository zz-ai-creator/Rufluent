"""Check the input and expand button on each pointer, key and DOM activation edge."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(prefix="combo-activation-", dir="target/rust")).resolve()
print(out, flush=True)
groups = {"pointer": 24, "keys": 23, "click": 11}
profiles = [(name, scale) for name in ("light", "dark") for scale in (1, 2)]
result = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "reference": reference.name,
          "cases": {}, "issues": [], "flatIssues": []}
jobs = []
references = {}
sequences = None


def scenario(actions, frames, name):
    position = None
    commands = []
    assert actions[0] == "start"
    for index, (action, row) in enumerate(zip(actions, frames, strict=True)):
        assert row["action"] == action
        if isinstance(action, list):
            position = action
            commands.append({"pointerMove": position})
        elif isinstance(action, dict):
            if "click" in action:
                # Activation.rv calls WebElement.click() without generating a mouse press.
                keys = {"Open Colors": "Control+j", "Colors": "Control+k"}
                commands.append({"key": keys[action["click"]]})
            else:
                assert list(action) in (["keyDown"], ["keyUp"])
                commands.append(action)
        elif action in ("down", "up"):
            assert position is not None
            commands.append({"pointer" + action.capitalize(): position})
        elif index:
            assert action in ("Tab", "Shift+Tab")
            commands.append({"key": action})
        image = f"{name}-{index}.png"
        assert row["image"] == image
        sha = hashlib.sha256((reference / image).read_bytes()).hexdigest()
        assert row["hashes"] == [sha] * 5
        assert hashlib.sha256((reference / "frames" / (sha + ".png")).read_bytes()).hexdigest() == sha
        commands.extend([{"advanceMs": 32}, {"tree": True}, {"screenshot": (out / image).as_posix()}])
    return commands


for theme, scale in profiles:
    key = f"{theme}-{scale}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0" and web["theme"] == theme and web["scale"] == scale
    assert {g: len(v) for g, v in web["cases"].items()} == groups
    if sequences is None:
        sequences = web["cases"]
    assert sequences == web["cases"]
    for group in groups:
        name = f"{key}-{group}"
        references[name] = web["states"][group]
        commands = scenario(sequences[group], references[name], name)
        path = out / f"{name}.json"
        path.write_text(json.dumps(commands, indent=2))
        jobs.append(dict(id=name, theme=theme, scale=scale, scenario=str(path), motion="reduce"))

matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs, indent=2))
run = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", "examples/comboboxes/src/Activation.rv",
                      "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                     capture_output=True)
(out / "matrix.trace.json").write_bytes(run.stdout)
(out / "stderr.log").write_bytes(run.stderr)
data = json.loads(run.stdout)
assert not run.returncode and data["ok"], out


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def flat_points(shell, scale):
    x, y, right, bottom = (round(v * scale) for v in edges(shell))
    mid_x, mid_y = (x + right) // 2, (y + bottom) // 2
    return {
        "top": (mid_x, y),
        "bottom": (mid_x, bottom - 1),
        "focus-line": (mid_x, bottom - 2 * scale),
        "left": (x, mid_y),
        "right": (right - 1, mid_y),
        "fill": (x + 3 * (right - x) // 4, mid_y),
    }


def compare(job, case):
    name, scale = job["id"], job["scale"]
    raw = case["result"]
    assert case["id"] == name and case["exitCode"] == 0 and raw["ok"]
    assert raw["behavior"] == "rust" and not raw["requiresVm"]
    assert len(raw["steps"]) == len(json.loads(Path(job["scenario"]).read_bytes()))
    assert all(row["ok"] for row in raw["steps"])
    metrics = result["cases"][name] = dict(steps=len(raw["steps"]), boxes=0, maxEdge=0, frames=[], flat=[])
    trees = [s["elements"] for s in raw["steps"] if s["action"] == "tree"]
    for index, (nodes, row) in enumerate(zip(trees, references[name], strict=True)):
        def check(field, actual, expected):
            if actual != expected:
                result["issues"].append([name, index, field, actual, expected])

        combo, = [n for n in nodes if n["role"] == "EditableComboBox"]
        arrow, = [n for n in nodes if n["role"] == "Button" and n["label"] == "Open Colors"]
        history, = [n["text"] for n in nodes if (n.get("text") or "").startswith("History ")]
        boxes = [n for n in nodes if n["role"] == "ListBox"]
        options = sorted([n for n in nodes if n["role"] == "Option"], key=lambda n: n["layoutBounds"]["y"])
        active = combo["activeDescendant"]
        check("active", [n["label"] for n in nodes if n["focused"]], [row["active"]] if row["active"] else [])
        check("value", combo["value"], row["value"])
        check("history", history, row["history"])
        check("expanded", [combo["expanded"], arrow["expanded"]], [row["expanded"]] * 2)
        check("controls", combo["controls"], boxes[0]["elementId"] if boxes else None)
        check("listbox", len(boxes), int(row["expanded"]))
        check("exposed", [[n["label"], n["selected"]] for n in options], row["exposed"])
        check("current", next((n["label"] for n in options if n["elementId"] == active), None), row["current"])
        check("reference", active is not None, row["current"] is not None)
        sel = combo["selection"]
        start, end = row["selection"]
        check("selection", [sel["text"], sel["caret"]], [row["value"][start:end], end])
        image = row["image"]
        with Image.open(reference / image) as source, Image.open(out / image) as native:
            assert source.size == native.size == (480 * scale, 520 * scale)
            red, green, blue = ImageChops.difference(source.convert("RGB"), native.convert("RGB")).split()
        diff = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        shell, input_box, arrow_box = row["boxes"][:3]
        assert (shell["cls"], input_box["cls"], arrow_box["cls"]) == (
            "fui-Combobox", "fui-Combobox__input", "fui-Combobox__expandIcon")
        flat = {label: diff.getpixel(pos) for label, pos in flat_points(shell, scale).items()}
        metrics["flat"].append(flat)
        for label, error in flat.items():
            if error > 1:
                result["flatIssues"].append([name, index, label, error])
        regions = {"viewport": diff}
        assert nodes.index(combo) > 0 and nodes[nodes.index(combo) - 1]["role"] is None
        parts = [nodes[nodes.index(combo) - 1], combo, arrow, *boxes, *options]
        check("boxes", len(parts), len(row["boxes"]))
        for j, (node, box) in enumerate(zip(parts, row["boxes"])):
            label = f"{j}-{box['cls']}"
            x, y, right, bottom = edges(box)
            error = max(abs(a-b) for a, b in zip(edges(node["layoutBounds"]), edges(box)))
            metrics["boxes"] += 1
            metrics["maxEdge"] = max(metrics["maxEdge"], error)
            if error > 1:
                result["issues"].append([name, index, label, "geometry", error])
            for m in (0, 4):
                crop = (x - m, y - m, right + m, bottom + m)
                regions[f"{label}+{m}"] = diff.crop(tuple(round(v * scale) for v in crop))
        frame = {}
        metrics["frames"].append(frame)
        for label, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[label] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                result["issues"].append([name, index, label, "pixels", over])


for job, case in zip(jobs, data["cases"], strict=True):
    compare(job, case)
(out / "report.json").write_text(json.dumps(result, indent=2))
print(len(jobs), sum(x["steps"] for x in result["cases"].values()), len(result["issues"]), len(result["flatIssues"]))
sys.exit(int(bool(result["issues"] or result["flatIssues"])))
