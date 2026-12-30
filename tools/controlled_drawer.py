"""Replay the controlled drawer scenario against pinned Fluent frames."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from context_regions import frame_regions, add_context_margin

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, ref = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="controlled-drawer-")).resolve()
print(out, flush=True)
read = lambda path: json.loads(path.read_bytes())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = dict(cli=sha(cli), cases={}, issues=[])
actions = [None] + [a for a in read(Path("examples/drawers/controlled.json")) if not next(iter(a)).startswith("assert")]
requests = [["escapeKeyDown", False], ["escapeKeyDown", False],
            ["backdropClick", False], ["escapeKeyDown", False]]
counts = [0, 0, 1, 2, 2, 2, 3, 3, 4, 4, 4]
focus = [None, "Close", "Close", "Close", "Close", None, None, "Allow", None, "After", "Close"]
jobs = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        data = read(ref / (key + ".json"))
        assert data["version"] == "9.75.0"
        assert [s["action"] for s in data["states"]] == actions and len(actions) == 11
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
            state = data["states"][i]
            assert state["requests"] == requests[:counts[i]]
            assert state["focus"] == focus[i] and state["focusTag"] == ("button" if focus[i] else "body")
            assert state["open"] == (i not in (0, 8, 9))
            history = "".join("-E" if reason == "escapeKeyDown" else "-B" for reason, _ in state["requests"])
            assert state["history"] == ("History " + history + "." if state["open"] else None)
            steps.extend([{"advanceMs": 100}, {"tree": True}])
            if state["open"]:
                steps.append({"inspect": {"label": "Report", "role": "Heading"}})
            steps.append({"screenshot": (out / shot).as_posix()})
        path = out / (key + ".json")
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs, indent=2))
proc = subprocess.run([cli, "test", "-p", "rufluent-drawers", "examples/drawers/src/Controlled.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
(out / "matrix.trace.json").write_bytes(proc.stdout)
(out / "stderr.log").write_bytes(proc.stderr)
assert proc.returncode == 0, proc.stderr[-1000:]


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


for job, case in zip(jobs, json.loads(proc.stdout)["cases"], strict=True):
    key, scale = job["id"], job["scale"]
    result = case["result"]
    assert result["engine"] == "native" and case["exitCode"] == 0
    assert case["id"] == key and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == len(read(Path(job["scenario"]))) and all(s["ok"] for s in result["steps"])
    headings = iter(s for s in result["steps"] if s["action"] == "inspect")
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    metrics = report["cases"][key] = dict(steps=len(result["steps"]), maxEdge=0, boxes=0, frames=[])
    for i, (nodes, state) in enumerate(zip(trees, read(ref / (key + ".json"))["states"], strict=True)):
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key, i, name, actual, expected])
        check("focus", [n["label"] for n in nodes if n["focused"]], [state["focus"]] if state["focus"] else [])
        check("history", [n["label"] for n in nodes if (n["label"] or "").startswith("History ")],
              [state["history"]] if state["history"] else [])
        check("open", any(n["role"] == "Dialog" for n in nodes), state["open"])
        if state["open"]:
            style = next(headings)["style"]
            heading, = [r for r in state["boxes"] if r["tag"] == "h2"]
            dialog, = [r for r in state["boxes"] if r["role"] == "dialog"]
            assert dialog["labelledBy"] == heading["id"] and heading["id"] and dialog["modal"] == "true"
            for field in ("fontWeight", "fontSize", "lineHeight"):
                check(field, style[field], float(heading[field].removesuffix("px")))
        shot = f"{key}-{i}.png"
        with Image.open(ref / shot) as a, Image.open(out / shot) as b:
            assert a.size == b.size == (1040 * scale, 640 * scale)
            r, g, b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        regions = frame_regions(out, shot, ImageChops.lighter(ImageChops.lighter(r, g), b))
        diff = regions["viewport"]
        title_id = None
        probes = [(760, 320)]
        for box in state["boxes"]:
            role = box["role"]
            name = box["name"]
            label = role + " " + name
            bounds = edges(box)
            regions[label] = diff.crop(tuple(round(v * scale) for v in bounds))
            add_context_margin(regions, label, scale, bounds)
            if role == "button":
                probes.extend([(box["x"] + 8, box["y"] + 16), (box["x"] + 0.5, box["y"] + 16)])
            elif role == "dialog":
                probes.extend([(12, 90), (box["width"] - 0.5, 320)])
            if role in ("button", "dialog", "h2"):
                expected = {"button": "Button", "dialog": "Dialog", "h2": "Heading"}[role]
                found = [n for n in nodes if n["label"] == name and n["role"] == expected]
            else:
                # Header, body and footer are anonymous layout boxes in the native tree.
                assert name in ("fui-DrawerHeader", "fui-DrawerBody", "fui-DrawerFooter")
                found = [n for n in nodes if n["type"] == "div" and not n["role"]
                         and max(abs(x-y) for x, y in zip(edges(n["layoutBounds"]), bounds)) <= 1]
            check(label + " matches", len(found), 1)
            if len(found) != 1:
                continue
            node = found[0]
            check(label + " hidden", node["accessibilityHidden"], False)
            if role == "dialog":
                check("modal", node["ariaModal"], True)
                title_id = node["labelledBy"]
                check("title reference", bool(title_id), True)
            if role == "h2":
                check("title association", node["elementId"], title_id)
                check("title level", node["level"], 2)
            error = max(abs(x-y) for x,y in zip(edges(node["layoutBounds"]), bounds))
            metrics["maxEdge"] = max(metrics["maxEdge"], error)
            metrics["boxes"] += 1
            if error > 1:
                report["issues"].append([key, i, label, "edge", error])
        flat = [diff.getpixel((int(x * scale), int(y * scale))) for x, y in probes]
        if max(flat) > 1:
            report["issues"].append([key, i, "flat", flat])
        frame = {"samples": flat}
        for name, region in regions.items():
            hist = region.histogram()
            frame[name] = dict(total=sum(hist), exact=sum(hist[1:]), over=sum(hist[9:]), peak=region.getextrema()[1])
            if sum(hist[9:]) * 100 > sum(hist):
                report["issues"].append([key, i, name, "pixels", sum(hist[9:])])
        metrics["frames"].append(frame)
    assert next(headings, None) is None
    print(key, metrics["steps"], metrics["maxEdge"], len(report["issues"]), flush=True)
(out / "report.json").write_text(json.dumps(report, indent=2))
sys.exit(int(bool(report["issues"])))
