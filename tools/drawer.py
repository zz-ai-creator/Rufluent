"""Compare drawer interaction, geometry and color samples with stable React frames."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine=sys.argv[1:]
root=Path(".local/m10/drawer")
entry=Path("examples/drawer/App.ruvue")
ref=Path("catalog/drawer-react.json")
web=json.loads(ref.read_text())
assert web["version"]=="9.75.0" and set(web["cases"])=={"light-1","light-2","dark-1","dark-2"}
files=[ref,*sorted(entry.parent.glob("*.ruvue")),Path("tools/drawer.py"),Path("tools/preview.py"),
       Path("crates/rufluent/components/RButton.ruvue"),Path("crates/rufluent/components/RTheme.ruvue"),
       *sorted(Path("crates/rufluent/components/overlay").glob("*Drawer*.ruvue")),
       *[Path("tools/reference")/n for n in ("drawer.cjs","drawer.jsx","stable.cjs","package-lock.json")]]
report=dict(engine=engine,cliSha256=digest(Path(cli)),browser=web["browser"],version=web["version"],
            sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
for key,trace in web["cases"].items():
    scheme,ratio=key.split("-")
    scale=int(ratio)
    assert len(trace)==19 and sum("frames" in row for row in trace)==7
    steps=[]
    rows=report["cases"][key]=[]
    for i,state in enumerate(trace):
        action=state["action"]
        steps.append({"key" if action in ("Tab","Shift+Tab","Enter","Escape") else "click":action})
        target=root/f"{key}-{i}-{engine}.png"
        scenario=root/f"{key}-{engine}.json"
        checks=[]
        if "frames" in state:
            checks.append({"screenshot":target.as_posix()})
        if "panel" in state["boxes"]:
            checks.extend({"inspect":label} for label in ("Close","Apply","Cancel"))
            checks.append({"assertStyle":{"label":"Settings","fontSize":20,"fontWeight":600}})
        else:
            checks.append({"assertHidden":"Apply"})
        checks.append({"assertFocused":state["focus"]})
        scenario.write_text(json.dumps(steps+checks))
        cmd=[cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
             "--theme",scheme,"--engine",engine,"--scale",ratio,"--scenario",str(scenario),"--json"]
        proc=preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data=json.loads(proc.stdout)
        if data.get("engine")!=engine:
            raise RuntimeError(data["diagnostics"])
        changes=[e["args"][0] for e in data.get("events",[]) if e["name"]=="changed"]
        row=dict(action=action,ok=data["ok"],changes=changes,buttons={})
        rows.append(row)
        if changes!=state["changes"]:
            report["issues"].append([key,i,"changes",changes])
        if not data["ok"]:
            row["failure"]=data["diagnostics"]
            report["issues"].append([key,i,data["diagnostics"][0]["message"]])
        elif len(data["steps"])!=len(steps+checks):
            raise ValueError("Incomplete replay")
        for step in data["steps"]:
            if step["action"]=="inspect" and step["ok"]:
                label=step["label"]
                box=step["bounds"]
                row["buttons"][label]=dict(bounds=box,focused=step["semantics"]["focused"])
                expected=state["boxes"][label]
                delta=max(abs(box[k]-expected[k]) for k in ("x","y","width","height"))
                if delta>1:
                    report["issues"].append([key,i,label,delta])
        if "frames" in state and any(s["action"]=="screenshot" and s["ok"] for s in data["steps"]):
            source=root/f"{key}-{i}.png"
            assert state["frames"]==[digest(source)]*5
            images=[Image.open(p).convert("RGB") for p in (source,target)]
            assert all(im.size==(1024*scale,720*scale) for im in images)
            row["native"]=digest(target)
            row["changedPixels"]=sum(n for n,c in ImageChops.difference(*images).getcolors(1024*720*scale*scale) if c!=(0,0,0))
            panel=state["boxes"]["panel"]
            primary=state["boxes"]["Apply"]
            points={"surface":(panel["x"]+40,panel["y"]+150),"primary":(primary["x"]+10,primary["y"]+16)}
            if panel["width"]<1024 or panel["height"]<720:
                points["outside"]=(15 if panel["x"] else 1008,120)
            row["colors"]={}
            for part,(x,y) in points.items():
                pair=[im.getpixel((round(x*scale),round(y*scale))) for im in images]
                row["colors"][part]=pair
                if pair[0]!=pair[1]:
                    report["issues"].append([key,i,part,pair])
    print(key,len(report["issues"]),flush=True)
Path(f"catalog/drawer-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
