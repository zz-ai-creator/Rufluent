"""Replay the reference event requests without assuming that a request was accepted."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
if len(sys.argv) < 4 or sys.argv[4:] not in ([], ["--trailing"]):
    raise SystemExit("Usage: dialog_control.py CLI RENDERER REFERENCE [--trailing]")
cli, renderer, reference = map(Path, sys.argv[1:4])
Path("target/rust").mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="dialog-control-")).resolve()
print(out, flush=True)
errors = {}
def replay(mode, steps):
    scenario = out / f"{mode}.json"
    scenario.write_text(json.dumps(steps))
    entry = "Initial" if mode in ("reverse", "action") else mode.title()
    if mode.startswith("trailing"):
        entry = "Trailing"
    proc = subprocess.run([cli, "test", "-p", "rufluent-dialogs", f"examples/dialogs/src/{entry}.rv",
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


modes = ["triggerless","initial","reverse","action","controlled","nested"]
if "--trailing" in sys.argv[4:]:
    modes.extend(["trailing", "trailingReverse"])
for mode in modes:
    states = json.loads((reference / f"{mode}.json").read_bytes())
    if mode.startswith("trailing"):
        key = "Tab" if mode == "trailing" else "Shift+Tab"
        assert [s["action"] for s in states] == [
            "rest", "Escape", key, "Enter", "Shift+Tab", "Shift+Tab", "Enter", "Escape"
        ]
        assert [s["focus"] for s in states] == [
            "Toggle", None, "Next", "Next", "Allow", "Open", "Toggle", "Open"
        ]
    else:
        assert len(states) == (6 if mode == "triggerless" else 16)
        assert states[0]["action"] == "rest"
    steps = []
    for state in states:
        if state["action"] == "outside":
            steps.extend({event:[24,240]} for event in ("pointerMove","pointerDown","pointerUp"))
        elif state["action"] != "rest":
            steps.append({"key":state["action"]})
        steps.extend([{"advanceMs":200},{"assertVisible":state["log"]}])
        for title in (["Outer","Inner"] if mode=="nested" else ["Outer"]):
            steps.append({"assertVisible" if title in state["visible"] else "assertHidden":
                          {"role":"Dialog","label":title}})
        steps.append({"assertFocused":state["focus"]})
    if mode == "triggerless":
        steps.append({"assertHidden":{"role":"Button","label":"Open"}})
    replay(mode, steps)

(out / "issues.json").write_text(json.dumps(errors,indent=2))
sys.exit(int(bool(errors)))
