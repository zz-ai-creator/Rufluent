"""Replay the reference event requests without assuming that a request was accepted."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="popover-control-")).resolve()
print(out, flush=True)
errors = {}
for mode, count in (("local", 7), ("initial", 4), ("controlled", 19)):
    states = json.loads((reference / f"{mode}.json").read_bytes())
    assert len(states) == count and states[0]["action"] == "rest"
    steps = []
    for state in states:
        if "point" in state:
            steps.append({"clickAt": state["point"]})
        elif state["action"] != "rest":
            steps.append({"key": state["action"]})
        steps.extend([
            {"advanceMs": 500},
            {"assertVisible": state["log"]},
            {"assertFocused": state["focus"]},
            {"assertSemantics": {"label":"Details", "role":"Button", "expanded":state["expanded"]}},
            {"assertVisible" if state["visible"] else "assertHidden": "Inside"},
        ])
    scenario = out / f"{mode}.json"
    scenario.write_text(json.dumps(steps))
    proc = subprocess.run([cli, "test", "-p", "rufluent-popovers", f"examples/popovers/src/{mode.title()}.rv",
                           "--scenario", scenario, "--ruvis-path", renderer, "--motion", "reduce",
                           "--engine", "native", "--json"],capture_output=True)
    (out / f"{mode}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    if proc.returncode or not data["ok"]:
        errors[mode] = data["diagnostics"][0]["message"][:400]
        print(mode, errors[mode], flush=True)
        continue
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(step["ok"] for step in data["steps"])
    print(mode, len(steps), flush=True)
(out / "issues.json").write_text(json.dumps(errors,indent=2))
sys.exit(int(bool(errors)))
