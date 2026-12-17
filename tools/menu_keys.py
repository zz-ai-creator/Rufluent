"""Compare keyboard focus, popup visibility and events with React."""
from pathlib import Path
import json
import sys
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/menu/App.ruvue")
root = Path(".local/m10/menu-keys")
ref = Path("catalog/menu-keys-react.json")
web = json.loads(ref.read_text())
files = [entry,entry.with_name("Before.ruvue"),entry.with_name("Commands.ruvue"),ref,Path("tools/menu_keys.py"),Path("crates/rufluent/components/RButton.ruvue"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue")),
         *[Path("tools/reference")/n for n in ("menu-keys.cjs","menu.jsx","stable.cjs","package-lock.json")]]
report = dict(version=web["version"],browser=web["browser"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"before","tab","reverse","cycle","space","disabled"}:
    raise ValueError("Unexpected reference")

for theme,ratio in (("light","1"),("light","2"),("dark","1"),("dark","2")):
    key = theme+"-"+ratio
    def run(action,steps=None,check=False):
        cmd = [cli,action,str(entry.with_name("Before.ruvue") if name=="before" else entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            if check and data.get("steps") and len(data["steps"])==len(steps) and not data["steps"][-1]["ok"]:
                return dict(data["steps"][-1],diagnostics=data["diagnostics"])
            raise RuntimeError(data["diagnostics"])
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete scenario")
        return data
    root.mkdir(parents=True, exist_ok=True)
    cases = report["cases"][key] = {}
    for name,trace in web["cases"].items():
        steps = []
        for state in trace:
            steps.append({"key":state["key"]})
            steps.extend([{"assertFocused":state["focus"]},
                          {"assertSemantics":{"label":"Actions","expanded":state["opened"],"hasPopup":True}}])
        try:
            data = run("test",steps)
            events = [e["args"][0] for e in data["events"] if e["name"] in ("openChange","command")]
            cases[name] = dict(events=events,steps=len(steps))
            if events!=trace[-1]["events"]:
                report["issues"].append([key,name,"events",events])
        except RuntimeError as error:
            diagnostics = error.args[0]
            if not isinstance(diagnostics,list) or not diagnostics or "step" not in diagnostics[0]:
                raise
            actions = [{"key":state["key"]} for state in trace]
            replay = run("test",actions+[{"inspect":"Actions"},{"inspect":"After"}])
            cases[name] = dict(failure=diagnostics,final=replay["steps"][-2:],
                               events=[e["args"][0] for e in replay["events"] if e["name"] in ("openChange","command")])
            report["issues"].append([key,name,diagnostics[0]["message"]])
Path(f"catalog/menu-keys-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
