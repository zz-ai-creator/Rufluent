"""Compare dynamic Field lifetimes and nested menu dismissal against Chromium."""
import json
import sys
from pathlib import Path
from evidence import digest
from lifetime import dynamic_issues
import preview

cli,renderer,engine=sys.argv[1:]
root=Path(".local/m10/relations")
root.mkdir(parents=True,exist_ok=True)
ref=Path("catalog/relations-react.json")
web=json.loads(ref.read_text())
assert web["version"]=="9.75.0"
files=[ref,Path("tools/lifetime.py"),Path("tools/relations.py"),Path("tools/preview.py"),Path("examples/field-links/Dynamic.ruvue"),
       *Path("examples/relations").glob("*.ruvue"),*Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue"),
       *[Path("crates/rufluent/components")/name for name in ("RTheme.ruvue","RButton.ruvue","forms/RCheckbox.ruvue","forms/RField.ruvue","forms/RLabel.ruvue")],
       *[Path("tools/reference")/name for name in ("relations.jsx","relations.cjs","stable.cjs","package-lock.json")]]
report=dict(cliSha256=digest(Path(cli)),engine=engine,version=web["version"],cases={},issues=[],
            sources={p.as_posix():digest(p) for p in sorted(files)})
for name,trace in web["cases"].items():
    dynamic=name=="dynamic"
    entry="examples/field-links/Dynamic.ruvue" if dynamic else "examples/relations/App.ruvue"
    rows=report["cases"][name]=[]
    steps=[]
    if dynamic:
        # Keep every mount and inspection in the same runtime and ID allocation scope.
        indexes=[]
        for row in trace:
            if row["action"]!="rest":
                steps.append({"click":row["action"]})
            indexes.append(len(steps))
            steps.append({"inspect" if row["visible"] else "assertHidden":"Access"})
        scenario=root/f"dynamic-{engine}.json"
        scenario.write_text(json.dumps(steps))
        cmd=[cli,"test",entry,"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
             "--scenario",str(scenario),"--json"]
        proc=preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data=json.loads(proc.stdout)
        if not data["ok"] or data.get("engine")!=engine or len(data["steps"])!=len(steps):
            raise RuntimeError(data["diagnostics"])
        report["dynamicSteps"]=[step["action"] for step in data["steps"]]
        for i,(refrow,index) in enumerate(zip(trace,indexes,strict=True)):
            result=dict(action=refrow["action"],ok=data["steps"][index]["ok"],step=index)
            rows.append(result)
            if refrow["visible"]:
                result["semantics"]=data["steps"][index]["semantics"]
        report["issues"].extend(dynamic_issues(rows,trace,report["dynamicSteps"]))
        continue
    for i,refrow in enumerate(trace):
        action=refrow["action"]
        if action in ("outside","sibling"):
            point=[360,200] if action=="outside" else [176,32]
            steps.extend([{"pointerDown":point},{"pointerUp":point}])
        elif action!="rest":
            steps.append({"key":action})
        checks=[{"assertVisible" if refrow["depth"]>=level else "assertHidden":item}
                for item,level in (("Copy",1),("Save",2))]
        checks.append({"assertFocused":refrow["focus"]})
        triggers=[item for item in refrow["triggers"] if item]
        checks.extend({"inspect":item["label"]} for item in triggers)
        checks.append({"inspect":refrow["focus"]})
        scenario=root/f"{name}-{i}-{engine}.json"
        scenario.write_text(json.dumps(steps+checks))
        cmd=[cli,"test",entry,"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
             "--scenario",str(scenario),"--json"]
        proc=preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data=json.loads(proc.stdout)
        if data.get("engine")!=engine:
            raise RuntimeError(data["diagnostics"])
        result=dict(action=action,ok=data["ok"])
        rows.append(result)
        closed=[e["args"][0] for e in data["events"] if e["name"]=="closed"]
        result["closed"]=closed
        if closed!=refrow["closed"]:
            report["issues"].append([name,i,"closed",refrow["closed"],closed])
        if not data["ok"]:
            result["diagnostics"]=data["diagnostics"]
            report["issues"].append([name,i,data["diagnostics"][0]["message"]])
            continue
        assert len(data["steps"])==len(steps+checks)
        inspected=[s["semantics"] for s in data["steps"] if s["action"]=="inspect"]
        focus=inspected.pop()
        result["focus"]=focus["name"]
        result["triggers"]=[dict(label=n["name"],expanded=n["expanded"],popup=n["hasPopup"]) for n in inspected]
        result["visible"]=[s["action"]=="assertVisible" for s in data["steps"]
                           if s["action"] in ("assertVisible","assertHidden")]
        if not focus["focused"] or focus["name"]!=refrow["focus"]:
            report["issues"].append([name,i,"focus",focus["name"]])
        for native,refitem in zip(result["triggers"],triggers,strict=True):
            if (native["label"]!=refitem["label"] or native["expanded"]!=(refitem["expanded"]=="true")
                    or native["popup"]!=(refitem["popup"]=="menu")):
                report["issues"].append([name,i,"trigger",native["label"]])
Path(f"catalog/relations-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
