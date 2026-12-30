"""Replay the reference event requests without assuming that a request was accepted."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference, timeline = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="tooltip-control-")).resolve()
print(out, flush=True)
errors = {}
def replay(mode, steps):
    scenario = out / f"{mode}.json"
    scenario.write_text(json.dumps(steps))
    proc = subprocess.run([cli, "test", "-p", "rufluent-tooltips", f"examples/tooltips/src/{mode.title()}.rv",
                           "--scenario", scenario, "--ruvis-path", renderer, "--motion", "reduce",
                           "--engine", "native", "--json"],capture_output=True)
    (out / f"{mode}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    if proc.returncode or not data["ok"]:
        errors[mode] = data["diagnostics"][0]["message"][:400]
        print(mode, errors[mode], flush=True)
        return
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(step["ok"] for step in data["steps"])
    print(mode, len(steps), flush=True)


for mode, count in (("local", 6), ("initial", 7), ("controlled", 17)):
    states = json.loads((reference / f"{mode}.json").read_bytes())
    assert len(states) == count and states[0]["action"] == "rest"
    steps = []
    for state in states:
        if state["action"] != "rest":
            steps.append({"key": state["action"]})
        steps.extend([
            {"advanceMs": 200},
            {"assertVisible": state["log"]},
            {"assertFocused": state["focus"]},
            {"assertSemantics": {"label":"Save", "role":"Button", "description":"Save changes"}},
            {"assertVisible" if state["visible"] else "assertHidden": {"label":"Save changes","role":"Tooltip"}},
        ])
    replay(mode, steps)

# Keep a standalone scenario and verify its ordered requests against all four browser captures.
steps = json.loads(Path("examples/tooltips/switch.json").read_bytes())
for key in ("light-1", "light-2", "dark-1", "dark-2"):
    source = json.loads((timeline / f"{key}.json").read_bytes())
    assert source["version"] == "9.75.0" and len(source["states"]) == 12
    expected = []
    for state in source["states"]:
        if "point" in state:
            expected.append({"pointerMove": state["point"]})
        elif state["action"] != "rest":
            expected.append({"key": state["action"]})
        expected.extend([{"advanceMs": 380}, {"assertVisible": "Events " + "".join(state["changes"]) + "."}])
    assert steps == expected, key
replay("switch", steps)
(out / "issues.json").write_text(json.dumps(errors,indent=2))
sys.exit(int(bool(errors)))
