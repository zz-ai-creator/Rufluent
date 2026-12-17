"""Compare native and Web focus, selection and dismissal across Tab directions."""
import json
from pathlib import Path
import preview
import sys

from evidence import digest

cli, ruvis = sys.argv[1:]
root = Path(".local/m10")
entry = Path("examples/fields/App.ruvue")
ref = json.loads((root/"select-tab.json").read_text())
if ref["version"] != "9.75.0" or len(ref["cases"]) != 6:
    raise ValueError("Incomplete Tab reference")
sources = [entry,Path("tools/select_tab.py"),Path("tools/reference/select-tab.cjs"),
           Path("tools/reference/app.jsx"),Path("tools/reference/package-lock.json"),
           Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in sources},
              version=ref["version"],browser=ref["browser"],cases={})
failed = []
for i,(name,trace) in enumerate(ref["cases"].items()):
    steps = [{"key":"Tab"},{"key":"Tab"},{"assertFocused":"Mode"}]
    for state in trace:
        steps.append({"key":state["action"]})
        steps.append({"assertSemantics":{"label":"Mode","role":"Select",
                                         "expanded":state["open"],"value":state["value"]}})
        count = len(state["events"])
        last = state["events"][-1][1] if count else "None"
        steps.append({"assertVisible":f"Changes {count} / {last}"})
        steps.append({"assertFocused":"Reset" if state["focus"]=="After" else state["focus"]})
    scenario = root/f"select-tab-{i}.json"
    scenario.write_text(json.dumps(steps))
    result = preview.run([cli,"test",str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                             "--scenario",str(scenario),"--json"],capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(result.stdout)
    failure = None
    if result.returncode or not data["ok"]:
        failure = data["diagnostics"][0]["message"]
        if not failure.startswith("Step "):
            raise RuntimeError(failure)
        failed.append(name)
    elif len(data["steps"])!=len(steps) or not all(s["ok"] for s in data["steps"]):
        raise RuntimeError("Incomplete trace")
    report["cases"][name] = dict(react=trace,emissions=data["events"],firstFailure=failure)
    print(name,failure or "matched",flush=True)
Path("catalog/select-tab.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(failed)))
