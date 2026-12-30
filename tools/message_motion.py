"""Check retention, reentry, motion geometry and five-frame MessageBarGroup references."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")


def timeline(mode, duration, extended=False):
    start = [0] if duration == 1 else [0, 100]
    samples = [0, 50, 100, 125, 150, 200] if duration != 1 and extended else start
    enter = samples + [duration] if mode == "both" else [None]
    return [(stage, ms) for stage, times in [
        ("initial", [None]), ("interrupt", start), ("resume", enter),
        ("exit", samples + [duration]), ("add", enter)
    ] for ms in times]


def schedule(out, reference, mode, extended=False):
    jobs, records = [], {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for motion in ("no-preference", "reduce"):
                key = f"{theme}-{scale}-{motion}-{mode}"
                web = json.loads((reference / (key + ".json")).read_bytes())
                assert web["version"] == "9.75.0"
                rows = records[key] = web["states"]
                assert [(r["stage"], r["ms"]) for r in rows] == timeline(mode, 1 if motion == "reduce" else 250, extended)
                actions = [{"advanceMs": 300}]
                stage, previous = "initial", 0
                for i, r in enumerate(rows):
                    assert r["shot"] == f"{key}-{i}.png"
                    assert r["frames"] == [hashlib.sha256((reference / r["shot"]).read_bytes()).hexdigest()] * 5
                    if r["stage"] != stage:
                        stage, previous = r["stage"], 0
                        label = "Dismiss" if stage in ("interrupt", "exit") else "Retry"
                        actions.extend([{"click": label}, {"pointerMove": [1, 1]}])
                    if r["ms"]:
                        actions.append({"advanceMs": r["ms"] - previous})
                        previous = r["ms"]
                    actions.extend([{"tree": True}, {"screenshot": (out / r["shot"]).as_posix()}])
                scenario = out / (key + ".json")
                scenario.write_text(json.dumps(actions))
                jobs.append(dict(id=key, theme=theme, scale=scale, motion=motion, scenario=str(scenario)))
    return jobs, records


def compare(out, reference, job, case, states, report):
    key, scale = job["id"], job["scale"]
    result = case["result"]
    assert case["id"] == key and case["exitCode"] == 0 and result["ok"]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert all(s["ok"] for s in result["steps"])
    assert len(result["steps"]) == len(json.loads(Path(job["scenario"]).read_bytes()))
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    observations = report["cases"][key] = []
    initial = {}
    for i, (tree, state) in enumerate(zip(trees, states, strict=True)):
        nodes = [e for e in tree if e["role"] == "Group"]
        names = ["Sync", "Connected", "Storage"] + (["Offline"] if state["bar"] else []) + [""]
        assert len(names) == state["count"] == len(state["boxes"])
        if [e["label"] for e in nodes] != names:
            report["issues"].append([key, i, "order", [e["label"] for e in nodes], names])
            continue
        ids = {e["label"]: (e["id"], e["labelledBy"]) for e in nodes}
        if not i:
            initial = ids
        if any(ids[k] != initial.get(k) for k in names if k != "Offline"):
            report["issues"].append([key, i, "other message replaced"])
        if "Offline" in ids:
            same = [a == b for a, b in zip(ids["Offline"], initial.get("Offline", (None, None)), strict=True)]
            if same != [state["same"]] * 2:
                report["issues"].append([key, i, "identity", same, state["same"]])
        actual, expected = [Image.open(folder / state["shot"]).convert("RGB") for folder in (out, reference)]
        assert actual.size == expected.size == (640 * scale, 360 * scale)
        red, green, blue = ImageChops.difference(actual, expected).split()
        diff = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        metrics = {}
        observations.append(dict(phase=state["stage"], ms=state["ms"], ids=ids, rows=metrics))
        for node, box in zip(nodes, state["boxes"], strict=True):
            name = node["label"] or "last"
            x, y, w, h = [box[k] * scale for k in ("x", "y", "width", "height")]
            bounds = node["bounds"]
            left, top, width, height = [bounds[k] * scale for k in ("x", "y", "width", "height")]
            native = (left, top, left + width, top + height)
            target = (math.floor(x), math.floor(y), math.ceil(x + w), math.ceil(y + h))
            edge = max(abs(a-b) for a, b in zip(native, target, strict=True))
            crop = diff.crop(target)
            over = sum(crop.histogram()[9:])
            flat = max(diff.getpixel((int(x + 6*scale), int(y + inset*scale))) for inset in (.5, 5))
            metrics[name] = [edge, over, crop.getextrema()[1], flat]
            if edge or flat > 1 or over > crop.width * crop.height * .01:
                report["issues"].append([key, i, name, metrics[name]])
        assert len(state["parts"]) == (20 if state["bar"] else 15)
        for n, part in enumerate(state["parts"]):
            x, y, w, h = [part[k] for k in ("x", "y", "width", "height")]
            for margin in ([0, 4] if part["part"] == "button" else [0]):
                region = (x-margin, y-margin, x+w+margin, y+h+margin)
                crop = diff.crop(tuple(round(v * scale) for v in region))
                assert crop.width and crop.height
                over = sum(crop.histogram()[9:])
                component = f"{n}-{part['part']}+{margin}"
                metrics[component] = [over, crop.getextrema()[1]]
                if over > crop.width * crop.height * .01:
                    report["issues"].append([key, i, component, metrics[component]])
        if sum(diff.histogram()[9:]) > actual.width * actual.height * .01:
            report["issues"].append([key, i, "viewport"])


def main(cli, renderer, reference, extended=False):
    import ruvis_pin
    env = ruvis_pin.environment(renderer)
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="message-motion-")).resolve()
    print(out, flush=True)
    report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
    source = Path("examples/messages/src/App.rv")
    variant = source.parents[1] / "target" / out.name / "Both.rv"
    variant.parent.mkdir(parents=True)
    raw = source.read_bytes()
    assert raw.count(b"<RMessageBarGroup class") == 1
    variant.write_bytes(raw.replace(b"<RMessageBarGroup class", b'<RMessageBarGroup animate="both" class'))
    for mode, entry in [("exit-only", source), ("both", variant)]:
        jobs, records = schedule(out, reference, mode, extended)
        matrix = out / (mode + ".json")
        matrix.write_text(json.dumps(jobs))
        proc = subprocess.run([cli, "test", "-p", "rufluent-messages", entry,
                               "--engine", "native", *ruvis_pin.renderer_args(renderer), "--matrix", matrix, "--json"],
                              capture_output=True, env=env)
        (out / (mode + ".trace.json")).write_bytes(proc.stdout)
        v = json.loads(proc.stdout)
        assert v["ok"] and not proc.returncode, str(v.get("diagnostics"))[:500]
        ruvis_pin.record_hosts(v, renderer, env, out / (mode + ".pin.json"), out / (mode + ".trace.json"))
        for job, case in zip(jobs, v["cases"], strict=True):
            compare(out, reference, job, case, records[job["id"]], report)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(len(report["cases"]), "cases,", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cli", "renderer", "reference"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--extended", action="store_true", help="Include 50, 125, 150 and 200 ms")
    sys.exit(main(**vars(parser.parse_args())))
