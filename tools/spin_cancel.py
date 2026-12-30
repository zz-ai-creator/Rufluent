"""Check timer retirement on host blur and mouse cancellation during a spin."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-cancel-")).resolve()
print(out, flush=True)
jobs = []
down, up = [244, 208], [244, 192]


def contact(phase):
    return {"contact": {"id": 7, "device": "mouse", "phase": phase, "point": up}}


for event in ("blur", "cancel"):
    for duration in (150, 600):
        name = f"{event}-{duration}"
        steps = [{"pointerMove": down}, {"pointerDown": down}, {"advanceMs": 301},
                 {"pointerUp": down}, {"advanceMs": 500}, {"pointerMove": up},
                 contact("start") if event == "cancel" else {"pointerDown": up},
                 {"advanceMs": duration}, {"tree": True},
                 contact("cancel") if event == "cancel" else {"blur": True},
                 {"advanceMs": 2000}, {"tree": True}]
        path = out / f"{name}.json"
        path.write_text(json.dumps(steps))
        jobs.append(dict(id=name, theme="light", scale=1, scenario=str(path)))
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "--engine", "native",
                       "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
(out / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for job, case in zip(jobs, data["cases"], strict=True):
    key = job["id"]
    result = case["result"]
    assert case["id"] == key and result["behavior"] == "rust" and not result["requiresVm"]
    assert result["ok"] and len(result["steps"]) == 12 and all(s["ok"] for s in result["steps"])
    histories = []
    for step in result["steps"]:
        if step["action"] == "tree":
            text, = [e["text"] for e in step["elements"] if (e.get("text") or "").startswith("Limit ")]
            assert text.endswith(",|end")
            histories.append([float(v) for v in text[6:-5].split(",")])
    expected = [4, 3, 4] if key.endswith("150") else [4, 3, 4, 5, 5]
    report["cases"][key] = histories
    print(key, [len(h) for h in histories])
    if histories != [expected, expected]:
        report["issues"].append(key)
(out / "report.json").write_text(json.dumps(report, indent=2))
raise SystemExit(int(bool(report["issues"])))
