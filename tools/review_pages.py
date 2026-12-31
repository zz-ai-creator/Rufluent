"""Replay the review page keyboard and pointer scenario against pinned Fluent frames."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops
from context_regions import frame_regions, add_context_margin

from context_matrix import themed_source
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, ref = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="review-pages-")).resolve()
print(out, flush=True)
read = lambda path: json.loads(path.read_bytes())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = dict(cli=sha(cli), cases={}, issues=[])
actions = [None] + [a for a in read(Path("examples/providers/ReviewPages.json")) if "key" in a or "click" in a]
jobs = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        data = read(ref / (key + ".json"))
        assert data["version"] == "9.75.0"
        assert [s["action"] for s in data["states"]] == actions and len(actions) == 13
        steps = []
        for i, action in enumerate(actions):
            if action and "click" in action:
                match, = [box for box in data["states"][i-1]["boxes"] if box["name"] == action["click"]]
                point = [round(match[axis] + match[extent] / 2) for axis, extent in (("x","width"),("y","height"))]
                steps.extend([{event: point} for event in ("pointerMove", "pointerDown", "pointerUp")])
            elif action:
                steps.append(action)
            shot = f"{key}-{i}.png"
            assert data["states"][i]["hashes"] == [sha(ref / shot)] * 5
            steps.extend([{"advanceMs": 100}, {"tree": True}, {"screenshot": (out / shot).as_posix()}])
        path = out / (key + ".json")
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))
cases = []
source = Path("examples/providers/src/ReviewPages.rv")
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    matrix = out / f"{theme}-matrix.json"
    matrix.write_text(json.dumps(group, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-providers", matrix,
                      out / f"{theme}-matrix.trace.json", themed_source(source, theme))
    (out / f"{theme}-stderr.log").write_bytes(proc.stderr)
    assert proc.returncode == 0, proc.stderr[-1000:]
    batch = json.loads(proc.stdout)
    assert batch["ok"] and [case["id"] for case in batch["cases"]] == [job["id"] for job in group]
    cases.extend(batch["cases"])


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


for job, case in zip(jobs, cases, strict=True):
    key, scale = job["id"], job["scale"]
    result = case["result"]
    assert case["id"] == key and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == len(read(Path(job["scenario"]))) and all(s["ok"] for s in result["steps"])
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    metrics = report["cases"][key] = dict(steps=len(result["steps"]), maxEdge=0, boxes=0, frames=[])
    for i, (nodes, state) in enumerate(zip(trees, read(ref / (key + ".json"))["states"], strict=True)):
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key, i, name, actual, expected])
        check("focus", [n["label"] for n in nodes if n["focused"]], [state["focus"]] if state["focus"] else [])
        check("title", any(n["label"] == state["title"] for n in nodes), True)
        shot = f"{key}-{i}.png"
        with Image.open(ref / shot) as a, Image.open(out / shot) as b:
            assert a.size == b.size == (580 * scale, 420 * scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        regions = frame_regions(out, shot, ImageChops.lighter(ImageChops.lighter(r, g), b))
        for box in state["textBoxes"]:
            add_context_margin(regions, box["name"], scale, edges(box))
        for x, y in [(8, 8), (8, 410), (570, 410)]:
            sample = regions["viewport"].getpixel((x * scale, y * scale))
            if sample > 1:
                report["issues"].append([key, i, "flat background", x, y, sample])
        for box in state["boxes"]:
            name = box["name"]
            add_context_margin(regions, name, scale, edges(box))
            found = [n for n in nodes if n["label"] == name and (n["role"] or "").lower() == box["role"]]
            check(name + " matches", len(found), 1)
            if len(found) != 1:
                continue
            node = found[0]
            check(name + " disabled", node["disabled"], box["disabled"])
            if box["expanded"] is not None:
                check(name + " expanded", node.get("expanded"), box["expanded"] == "true")
            error = max(abs(x-y) for x,y in zip(edges(node["layoutBounds"]), edges(box)))
            metrics["maxEdge"] = max(metrics["maxEdge"], error)
            metrics["boxes"] += 1
            if error > 1:
                report["issues"].append([key, i, name, "edge", error])
        frame = {}
        for name, region in regions.items():
            hist = region.histogram()
            frame[name] = dict(total=sum(hist), exact=sum(hist[1:]), over=sum(hist[9:]), peak=region.getextrema()[1])
            if sum(hist[9:]) * 100 > sum(hist):
                report["issues"].append([key, i, name, "pixels", sum(hist[9:])])
        metrics["frames"].append(frame)
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)
(out / "report.json").write_text(json.dumps(report, indent=2))
sys.exit(int(bool(report["issues"])))
