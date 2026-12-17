"""Replay browser key sequences in the native fields example and retain failed gates."""
import json
from pathlib import Path
import preview
import sys
from evidence import digest

cli, ruvis = sys.argv[1:]
out = Path(".local/m10")
ref = json.loads((out/"keys-react.json").read_text())
cases = json.loads(Path("examples/fields/keys.json").read_text())
if ref["version"] != "9.75.0" or set(ref["tests"]) != set(cases):
    raise ValueError("Unexpected keyboard reference")
sources = [Path("tools/keys.py"),Path("tools/reference/package-lock.json"),Path("examples/fields/App.ruvue"),Path("examples/fields/keys.json"),
           Path("tools/reference/keys.cjs"),Path("tools/reference/app.jsx"),
           Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(cliSha256=digest(Path(cli)), reference=ref["version"], browser=ref["browser"],
              sources={p.as_posix():digest(p) for p in sorted(sources)}, cases={})
failed = []
for name, keys in cases.items():
    reference = ref["tests"][name]
    if reference["keys"] != keys:
        raise ValueError("Reference and native key sequences differ")
    steps = []
    for key, state in zip(keys,reference["trace"],strict=True):
        steps.append({"key":key})
        steps.append({"assertVisible":"Alex / "+state["value"]})
        steps.append({"assertSemantics":{"label":"Mode","role":"Select",
                                         "expanded":state["open"],"value":state["value"]}})
        count = len(state["events"])
        last = state["events"][-1][1] if count else "None"
        steps.append({"assertVisible":f"Changes {count} / {last}"})
        steps.append({"assertVisible" if state["open"] else "assertHidden":"Automatic"})
        steps.append({"assertFocused":{"INPUT":"Name","SELECT":"Mode"}[state["focus"]]})
    scenario = out/f"keys-{name}.json"
    scenario.write_text(json.dumps(steps))
    result = preview.run([cli,"test","examples/fields/App.ruvue","--backend","ruvis",
                             "--ruvis-path",ruvis,"--scenario",str(scenario),"--json"],
                             capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(result.stdout)
    failure = None
    if result.returncode or not data["ok"]:
        message = data["diagnostics"][0]["message"]
        if not message.startswith("Step "):
            raise RuntimeError(message)
        failure = message
        failed.append(name)
    actual = data.get("events")
    if failure is None:
        expected = [(event,[value]) for kind,value in reference["trace"][-1]["events"]
                    for event in ("update:modelValue","change")]
        if len(data["steps"]) != len(steps) or not all(s["ok"] for s in data["steps"]):
            raise ValueError("Incomplete replay")
        if (not isinstance(actual,list) or [(e["name"],e["args"]) for e in actual] != expected
                or any(e["sequence"]!=i for i,e in enumerate(actual,1))):
            failure = "Incorrect event sequence or payload"
            failed.append(name)
    report["cases"][name] = dict(emissions=actual,reference=reference, nativeSteps=steps, firstFailure=failure,
                                 nativeFocusVerified=failure is None)
    print(name, failure or "Visible values and event counts match",flush=True)
Path("catalog/select-keys.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(failed)))
