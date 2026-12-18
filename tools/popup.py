"""Replay real Select dismissal traces and check sibling displacement separately."""
import json
from pathlib import Path
import preview
import sys
from evidence import digest

cli,ruvis = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
if engine not in ("quickjs", "v8"):
    raise ValueError("Unsupported engine")
root = Path("target/popup") / engine
root.mkdir(parents=True, exist_ok=True)
entry = Path("examples/popup/App.ruvue")
ref = Path("catalog/popup-react.json")
web = json.loads(ref.read_text())
sources = [ref,entry,Path("tools/popup.py"),Path("tools/reference/popup.cjs"),
           Path("tools/reference/app.jsx"),Path("tools/reference/package-lock.json"),
           Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in sources},cases={})
if web["version"]!="9.75.0" or len(web["cases"])!=5:
    raise ValueError("Incomplete React popup reference")
cases = {}
for name,trace in web["cases"].items():
    steps = []
    for state in trace[1:]:
        action = state["action"]
        if action in ("Mode","After"):
            steps.extend([{"hover":action},{"press":action},{"release":action}])
        else:
            steps.append({"key":action})
        steps.append({"assertVisible":f"Clicks {state['clicks']}"})
        steps.append({"assertSemantics":{"label":"Mode","role":"Select",
                                         "expanded":state["open"],"value":state["value"]}})
        steps.append({"assertFocused":"After" if state["focus"]=="BUTTON" else state["focus"]})
    cases[name] = steps
if any(len({s["afterY"] for s in trace})!=1 for trace in web["cases"].values()):
    raise ValueError("Unexpected sibling reflow in browser")
bounds = {"assertBounds":{"label":"After","y":136}}
cases["layout"] = [bounds,{"click":"Mode"},{"assertVisible":"Automatic"},bounds]
failed = []
for name,steps in cases.items():
    path = root / f"{name}.json"
    path.write_text(json.dumps(steps))
    proc = preview.run([cli,"test",str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                           "--engine",engine,"--scenario",str(path),"--json"],capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(proc.stdout)
    failure = None
    if proc.returncode or not data["ok"]:
        failure = data["diagnostics"][0]["message"]
        if not failure.startswith("Step "):
            raise RuntimeError(failure)
        failed.append(name)
    elif len(data["steps"])!=len(steps) or not all(s["ok"] for s in data["steps"]):
        raise RuntimeError("Incomplete trace")
    report["cases"][name] = dict(emissions=data["events"],firstFailure=failure)
    print(name,failure or "matched",flush=True)
(root / "report.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(failed)))
