"""Replay start-drawer motion on the native clock against pinned Chrome frames."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")

cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="drawer-motion-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def compare(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0"
    times = [0, 1] if motion == "reduce" else [0, 50, 125, 200, 250]
    states = web["states"]
    assert [(s["stage"], s["ms"]) for s in states] == [
        (stage, ms) for stage in ("enter", "exit", "reopen") for ms in times]
    actions, shots = [], []
    for state in states:
        stage, ms = state["stage"], state["ms"]
        shot = f"{key}-{stage}-{ms}.png"
        assert state["hashes"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        animation, = state["timing"]
        assert animation["part"] == "fui-InlineDrawer" and animation["timing"]["duration"] == times[-1]
        if not ms and stage != "enter":
            actions.extend({event: state["clickAt"]} for event in ("pointerMove", "pointerDown", "pointerUp"))
        if ms:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        if ms == times[-1]:
            actions.append({"assertHidden" if stage == "exit" else "assertVisible": "Report"})
        actions.append({"screenshot": (out / shot).as_posix()})
        shots.append(shot)
    path = out / f"{key}.json"
    path.write_text(json.dumps(actions, indent=2))
    proc = subprocess.run([cli, "test", "-p", "rufluent-drawers", "--engine", "native",
                           "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale),
                           "--motion", motion, "--scenario", path, "--json"], capture_output=True)
    (out / f"{key}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert data["ok"] and not proc.returncode, data["diagnostics"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(data["steps"]) == len(actions) and all(step["ok"] for step in data["steps"])
    case = report["cases"][key] = {"steps": len(actions), "frames": {}}
    for state, shot in zip(states, shots, strict=True):
        with Image.open(reference / shot) as a, Image.open(out / shot) as b:
            assert a.size == b.size == (1040*scale, 640*scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        frame = case["frames"][shot] = {}
        rect = state["metrics"]
        assert (rect is None) == (state["stage"] == "exit" and state["ms"] == times[-1])
        crops = {"viewport": diff}
        if rect:
            assert rect["width"] == 320 and rect["height"] == 640
            right = round((rect["x"] + rect["width"]) * scale)
            if right > 0:
                crops["panel"] = diff.crop((0, 0, right, diff.height))
            if right >= 8 * scale:
                frame["flat"] = diff.getpixel((right // 2, 320 * scale))
                if frame["flat"] > 1:
                    report["issues"].append([shot, "flat", frame["flat"]])
        for label, crop in crops.items():
            over = sum(crop.histogram()[9:])
            frame[label] = [over, crop.getextrema()[1]]
            if over > crop.width * crop.height * .01:
                report["issues"].append([shot, label, over])
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(key, len(actions), len(report["issues"]), flush=True)


for theme in ("light", "dark"):
    for scale in (1, 2):
        for motion in ("no-preference", "reduce"):
            compare(theme, scale, motion)
sys.exit(int(bool(report["issues"])))
