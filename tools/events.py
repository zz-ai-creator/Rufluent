"""Exercise live Rust events on both input paths without a script VM."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer = sys.argv[1:]
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="events-"))
print(out, flush=True)
scenario = Path("examples/events/test.json")
steps = json.loads(scenario.read_bytes())
lines = json.loads(scenario.with_name("multiline.json").read_bytes())
report = {"cli": hashlib.sha256(Path(cli).read_bytes()).hexdigest(), "cases": {}}
for theme in ("light", "dark"):
    for scale in ("1", "2"):
        key = f"{theme}-{scale}"
        command = [cli, "test", "-p", "rufluent-events", "--engine", "native",
                   "--ruvis-path", renderer, "--theme", theme, "--scale", scale, "--json"]
        def run(actions, suffix):
            path = out / f"{key}-{suffix}.json"
            path.write_text(json.dumps(actions))
            result = subprocess.run(command + ["--scenario", str(path)], capture_output=True)
            (out / f"{key}-{suffix}.trace.json").write_bytes(result.stdout)
            data = json.loads(result.stdout)
            assert not result.returncode and data["ok"], str(data["diagnostics"])[:500]
            assert not data["requiresVm"] and data["behavior"] == "rust"
            assert len(data["steps"]) == len(actions) and all(step["ok"] for step in data["steps"])
            return data["steps"]

        locked = run([{"inspect":"Locked"}], "inspect")[0]
        assert locked["semantics"]["disabled"]
        box = locked["layoutBounds"]
        point = [round(box[axis]+box[extent]/2) for axis,extent in (("x","width"),("y","height"))]
        actions = steps + [{"pointerMove":point},{"pointerDown":point},{"pointerUp":point}] + lines + [
            {"assertVisible":"Bubble name-A name-AB rejected-Basex rejected-Basey memo-editor-A memo-editor-A/ memo-editor-A/B memo-editor-A/BC|end"}
        ] + steps[-3:]
        run(actions, "events")
        report["cases"][key] = len(actions)
        (out / "report.json").write_text(json.dumps(report, indent=2))
        print(key, len(actions))
