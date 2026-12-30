"""Replay pointer feedback using the ordinary spin root threshold."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from avatar_cold import frame, compare

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
pressed = sys.argv[4:] == ["--pressed"]
keyboard = sys.argv[4:] == ["--keyboard"]
assert pressed or keyboard or len(sys.argv) == 4
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-feedback-")).resolve()
print(root, flush=True)
jobs, states = [], {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        source = json.loads((reference / f"{key}.json").read_bytes())
        assert source["version"] == "9.75.0"
        states[key] = source["states"]
        assert len(states[key]) == (16 if keyboard else 24 if pressed else 14)
        steps = []
        for i, state in enumerate(states[key]):
            if keyboard:
                keys = ["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", "ArrowUp", "ArrowDown"]
                assert state["part"] == keys[i // 2] and state["phase"] == ("keyDown", "keyUp")[i % 2]
                if i in (0, 14):
                    steps.append({"key": "Tab"})
                steps.append({state["phase"]: state["part"]})
                steps.append({"inspect": {"role": "SpinButton", "label": state["editor"]["label"]}})
            elif pressed:
                assert state["phase"] == ("pointerDown", "pointerUp", "pointerMove")[i % 3]
                if i % 3 == 0:
                    steps.append({"pointerMove": state["point"]})
                steps.append({state["phase"]: [3, 3] if i % 3 == 2 else state["point"]})
                steps.append({"advanceMs": 96})
                steps.append({"inspect": {"role": "SpinButton", "label": state["editor"]["label"]}})
            else:
                steps.append({"pointerMove": state["point"]})
            steps.append({"screenshot": (root / f"{key}-{i}.png").as_posix()})
        path = root / f"{key}.json"
        path.write_text(json.dumps(steps))
        jobs.append(dict(id=key, theme=theme, scale=scale, scenario=str(path)))
matrix = root / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "--engine", "native",
                       "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for run, job in zip(data["cases"], jobs, strict=True):
    key, result = run["id"], run["result"]
    assert key == job["id"] and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == (50 if keyboard else 104 if pressed else 28) and all(s["ok"] for s in result["steps"])
    if keyboard or pressed:
        readings = [s["semantics"] for s in result["steps"] if s["action"] == "inspect"]
        for index, (reading, state) in enumerate(zip(readings, states[key], strict=True)):
            for field in ("value", "focused"):
                if reading[field] != state["editor"][field]:
                    report["issues"].append([key, index, field, reading[field], state["editor"][field]])
    samples = report["cases"][key] = []
    for i, state in enumerate(states[key]):
        name = f"{key}-{i}.png"
        a, b = frame(reference / name, state["hashes"]), frame(root / name)
        assert a.size == b.size == (272 * job["scale"], 512 * job["scale"])
        regions = {}
        for target in states[key]:
            index = target["index"]
            if index in regions:
                continue
            box = target["box"]
            x, y, w, h = [box[k] for k in ("x", "y", "width", "height")]
            region = tuple(round(v*job["scale"]) for v in (x-4, y-4, x+w+4, y+h+4))
            crop = a.crop(region)
            diff = regions[index] = compare(crop, b.crop(region))
            if diff["over8"] > crop.width * crop.height * .01:
                report["issues"].append([key, i, index, diff])
        samples.append(regions)
    print(key, len(samples), len(report["issues"]))
(root / "report.json").write_text(json.dumps(report, indent=2))
sys.exit(int(bool(report["issues"])))
