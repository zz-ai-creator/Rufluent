"""Compare generated Field associations against Chrome without equating framework IDs."""
from pathlib import Path
import json
import sys
from evidence import digest
import preview
import subprocess

cli,renderer,engine=sys.argv[1:]
folder=Path("examples/field-links")
ref=Path("catalog/field-links-react.json")
web=json.loads(ref.read_text())
assert web["version"]=="9.75.0" and len(web["rows"])==2
assert web["frames"]==[digest(Path(".local/m10/field-links/rest.png"))]*5
files=[ref,folder/"App.ruvue",folder/"test.json",Path("tools/field_links.py"),Path("tools/preview.py"),
       Path("crates/rufluent/components/RTheme.ruvue"),
       *[Path("crates/rufluent/components/forms")/("R"+n+".ruvue") for n in ("Checkbox","Field","Label")],
       *[Path("tools/reference")/n for n in ("field-links.jsx","field-links.cjs","stable.cjs","package-lock.json")]]
report=dict(engine=engine,version=web["version"],cliSha256=digest(Path(cli)),cases={},issues=[],
            sources={p.as_posix():digest(p) for p in files})
for theme in ("light","dark"):
    for scale in ("1","2"):
        key=theme+"-"+scale
        cmd=[cli,"test",str(folder/"App.ruvue"),"--backend","ruvis","--ruvis-path",renderer,
             "--theme",theme,"--engine",engine,"--scale",scale,"--scenario",str(folder/"test.json"),"--json"]
        root=Path(".local/m10/field-links")
        scenario=root/f"{engine}-{key}.json"
        original=json.loads((folder/"test.json").read_bytes())
        labels=[step["click"] for step in original if "click" in step]
        assert labels==["Permissions","Options"]
        def run(steps):
            scenario.write_text(json.dumps(steps),encoding="utf8")
            command=[*cmd[:-2],str(scenario),"--json"]
            proc=preview.run(command,capture_output=True,encoding="utf8",timeout=150)
            data=json.loads(proc.stdout)
            if not data["ok"] or data["engine"]!=engine or len(data["steps"])!=len(steps):
                raise RuntimeError(data["diagnostics"])
            return data
        inspected=run([{"inspect":label} for label in labels])
        points={}
        for label,step in zip(labels,inspected["steps"],strict=True):
            box=step["bounds"]
            assert step["semantics"]["role"]=="Label" and box["width"]>0 and box["height"]>0
            points[label]=[round(box[a]+box[b]/2) for a,b in (("x","width"),("y","height"))]
        pointer=[]
        for step in original:
            if "click" in step:
                point=points[step["click"]]
                pointer.extend([{"pointerDown":point},{"pointerUp":point}])
            else:
                pointer.append(step)
        data=run(pointer)
        # Keep the original name-based activation as an independent mandatory gate.
        named=subprocess.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        direct=json.loads(named.stdout)
        if named.returncode or not direct["ok"] or direct["engine"]!=engine or len(direct["steps"])!=len(original):
            if not direct.get("diagnostics"):
                raise RuntimeError("Missing label activation result")
            report["issues"].append([key,"named click",direct["diagnostics"]])
        report.setdefault("activation",{})[key]=dict(points=points,pointer=True,named=direct["ok"])
        controls=[n["semantics"] for n in data["steps"][:2]]
        assert len({c["elementId"] for c in controls if c["elementId"]})==2
        report["cases"][key]=controls
        for i,(native,reference) in enumerate(zip(controls,web["rows"],strict=True)):
            assert reference["associated"] and reference["checked"] and reference["focused"]
            for prop in ("required","invalid","description"):
                if native[prop]!=reference[prop]:
                    report["issues"].append([key,i,prop])
            ids=native["describedBy"].split()
            if len(set(ids))!=len(reference["ids"]) or (i==0 and ids[-1]!="extra"):
                report["issues"].append([key,i,"description IDs"])
Path(f"catalog/field-links-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
