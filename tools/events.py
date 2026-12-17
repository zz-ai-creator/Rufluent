"""Replay identical actions and independently compare values and ordered callbacks."""
import json
import re
from pathlib import Path
import subprocess
import preview
import sys
from evidence import digest

cli, ruvis = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv)>3 else "quickjs"
if engine not in ("quickjs","v8"):
    raise ValueError("Unsupported engine")
root = Path(".local/m10")
entry = Path("examples/events/App.ruvue")
actions = entry.with_name("actions.json")
cases = json.loads(actions.read_text(encoding="utf8"))
ref = json.loads((root/"events-react.json").read_text(encoding="utf8"))
if ref["version"] != "9.75.0" or ref["cases"].keys()!=cases.keys():
    raise ValueError("Unexpected reference")
files = [entry,actions,Path("examples/probes/activation.rs"),Path("tools/reference/events.cjs"),Path("tools/reference/events.jsx"),
         Path("tools/reference/package-lock.json"),Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(engine=engine, reference=ref["version"], browser=ref["browser"],
              sources={p.as_posix():digest(p) for p in sorted(files)},cases={})
failures = []
rust = subprocess.run([sys.executable,"tools/focus.py",ruvis,"activation"], capture_output=True,
                      encoding="utf8",timeout=250)
measurements = re.findall(r"move=(\d+) return=(true|false) expected=(true|false) actual=(true|false)", rust.stdout)
if len(measurements)!=6 or rust.returncode not in (0,1):
    raise RuntimeError(rust.stderr or "Missing Rust movement observation")
report["movement"] = []
for observed, browser in zip(measurements,ref["movement"],strict=True):
    delta,back,expected,actual = observed
    if int(delta)!=browser["dx"] or (back=="true")!=browser["back"]:
        raise ValueError("Different native and browser pointer paths")
    if browser["events"] != (["Save"] if expected=="true" else []):
        raise ValueError("Pointer activation reference has changed")
    matches = expected==actual
    report["movement"].append(dict(browser=browser, nativeActivated=actual=="true", matches=matches))
    if not matches:
        failures.append(("movement",delta))
print("Pointer movement failures:",failures,flush=True)
for name, sequence in cases.items():
    trace = ref["cases"][name]
    if [item["action"] for item in trace] != sequence:
        raise ValueError("Inconsistent actions: "+name)
    row = report["cases"][name] = dict(react=trace,checks={})
    for field in ("value","events"):
        steps = []
        for item in trace:
            steps.append(item["action"])
            text = "Value["+item["value"]+"]" if field=="value" else " ".join(["Events",*item["events"]])
            steps.append({"assertVisible":text})
        path = root/f"events-{name}-{field}.json"
        path.write_text(json.dumps(steps,ensure_ascii=False),encoding="utf8")
        result = preview.run([cli,"test",str(entry),"--scenario",str(path),"--backend","ruvis",
                                 "--ruvis-path",ruvis,"--engine",engine,"--json"],
                                capture_output=True,encoding="utf8",timeout=160)
        data = json.loads(result.stdout)
        failure = None
        if not data["ok"] or result.returncode:
            failure = data["diagnostics"][0]["message"]
            if not failure.startswith("Step "):
                raise RuntimeError(failure)
            failures.append((name,field))
        elif len(data["steps"]) != len(steps) or not all(s["ok"] for s in data["steps"]):
            raise RuntimeError("Incomplete trace")
        row["checks"][field] = failure
    print(name,row["checks"],flush=True)
Path("catalog/events-"+engine+".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",
                                                 encoding="utf8",newline="\n")
sys.exit(int(bool(failures)))
