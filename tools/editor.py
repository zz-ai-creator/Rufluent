"""Cross-check editor metadata, Tab selection, replacement and undo with React."""
import json
from pathlib import Path
import re
import sys
from evidence import digest
import preview

cli,ruvis = sys.argv[1:]
root = Path(".local/m10")
entry = Path("examples/editor/App.ruvue")
reference = Path("catalog/editor-react.json")
ref = json.loads(reference.read_text())
if ref["version"]!="9.75.0" or len(ref["cases"])!=8:
    raise ValueError("Incomplete React reference")
sources = [entry,reference,Path("tools/editor.py"),Path("tools/preview.py"),
           Path("tools/reference/editor.cjs"),Path("tools/reference/variants.jsx"),
           Path("tools/reference/package-lock.json"),Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in sources},cases={})
failed = []
for key,trace in ref["cases"].items():
    theme, variant = key.split("-")
    index = ["plain","readonly","empty","invalid"].index(variant)
    label = ["Name","Locked","Empty","Invalid"][index]
    steps = [{"key":"Tab"} for _ in range(index)]
    for i,item in enumerate(trace):
        steps.append({"key":item["key"]})
        steps.append({"assertFocused":label})
        steps.append({"assertSemantics":{"label":label,**{k:item[k] for k in ("value","invalid","readOnly","placeholder")}}})
        if not i:
            color = bytes(int(c) for c in re.findall(r"[0-9]+",item["color"])).hex()
            steps.append({"assertStyle":{"label":label,"placeholderColor":"#"+color}})
        steps.append({"assertSelection":{"label":label,"text":item["selection"]}})
    scenario = root/f"editor-{key}.json"
    scenario.write_text(json.dumps(steps))
    proc = preview.run([cli,"test",str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                        "--theme",theme,"--scenario",str(scenario),"--json"],capture_output=True,encoding="utf8",timeout=180)
    data = json.loads(proc.stdout)
    failure = None
    if proc.returncode or not data["ok"]:
        failure = data["diagnostics"][0]["message"]
        if not failure.startswith("Step "):
            raise RuntimeError(failure)
    elif len(data["steps"])!=len(steps) or not all(s["ok"] for s in data["steps"]):
        raise RuntimeError("Incomplete trace")
    elif [(e["name"],e["args"]) for e in data["events"]] != [
            ("update:modelValue",[v]) for _,v in trace[-1]["events"]]:
        failure = "Model change events differ"
    if failure:
        failed.append(key)
    report["cases"][key] = dict(firstFailure=failure,emissions=data["events"])
    print(key,failure or "matched",flush=True)
Path("catalog/editor.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(failed)))
