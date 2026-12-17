"""Run serial native probes with the explicit Ruvis backend."""
import json
from evidence import artifacts, digest, sources
import preview
import sys
from pathlib import Path

scale = int(sys.argv[3]) if len(sys.argv)>3 else 1
if scale not in (1, 2):
    raise ValueError("Expected scale 1 or 2")
out = Path(".local/m10") / ("2x" if scale==2 else ".")
out.mkdir(parents=True, exist_ok=True)
cli, ruvis = sys.argv[1:3]
manifest = out / "native-capture.json"
manifest.unlink(missing_ok=True)
initial = sources("native")
labels = dict(button="Save", input="Name", select="Mode")
for theme in ("light", "dark"):
    trace = {}
    def run(action, case, steps=None, app="App"):
        command = [cli, action, f"apps/fixtures/{app}.ruvue", "--backend", "ruvis",
                   "--ruvis-path", ruvis, "--theme", theme, "--scale", str(scale), "--json"]
        if steps:
            scenario = out / f"{theme}-{case}.json"
            scenario.write_text(json.dumps(steps), encoding="utf8")
            command.extend(["--scenario", str(scenario)])
        result = preview.run(command, capture_output=True, encoding="utf8", timeout=200)
        (out / f"{theme}-{case}-result.json").write_text(result.stdout, encoding="utf8")
        trace[case] = result.returncode or int(not json.loads(result.stdout)["ok"])
        if trace[case]:
            print(case, (result.stdout or result.stderr)[-350:])
            if action == "tree":
                sys.exit(1)
    def shot(state):
        path = out / f"{theme}-native-{state}.png"
        path.unlink(missing_ok=True)
        return {"screenshot": path.as_posix()}
    run("tree", "tree")
    run("test", "focus", [shot("rest")] + [step for tag in labels for step in ({"key":"Tab"}, shot(tag+"-focus"))])
    for tag, label in labels.items():
        run("test", tag, [{"hover":label}, shot(tag+"-hover"), {"press":label}, shot(tag+"-press"), {"release":label}])
    run("test", "disabled", [shot("disabled")] + [{"assertDisabled":v} for v in labels.values()], "Disabled")
    run("test", "selection", [{"click":"Mode"},shot("expanded"),{"click":"Manual"},{"assertHidden":"Automatic"},{"assertVisible":"Manual"}])
    run("test", "edit", [{"click":"Name"},{"key":"a"},shot("edited")])
    (out / f"{theme}-trace.json").write_text(json.dumps(trace))
    if any(trace.values()):
        sys.exit(1)

if initial != sources("native"):
    raise SystemExit("Native sources changed during capture")
files = {name: digest(out/name) for name in artifacts("native")}
manifest.write_text(json.dumps(dict(scale=scale, sources=initial, files=files), indent=2))
