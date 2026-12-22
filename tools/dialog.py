"""Check modal focus order, visible actions, action rectangles and exact color samples."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/dialog")
entry = Path("examples/dialog/App.ruvue")
ref = root/"react.json"
web = json.loads(ref.read_text())
files = [ref, entry, entry.with_name("Example.ruvue"), entry.with_name("test.json"),
         Path("tools/dialog.py"), Path("tools/preview.py"),
         Path("crates/rufluent/components/RButton.ruvue"), Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/overlay").glob("RDialog*.ruvue")),
         *[Path("tools/reference")/f for f in ("dialog.cjs","dialog.jsx","stable.cjs","package-lock.json")]]
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","dark-1","light-2","dark-2"}
report = dict(engine=engine, version=web["version"], browser=web["browser"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
for key,trace in web["cases"].items():
    scheme, ratio = key.split("-")
    scale = int(ratio)
    assert len(trace)==10 and trace[-1]["focusHistory"]==[None,None,None]
    assert all(s["semantics"]==dict(modal="true",title="Save changes?",heading="H2",level=None)
               for s in trace if s["open"])
    steps = []
    results = report["cases"][key] = []
    source = root/f"{key}.png"
    assert trace[1]["frames"] == [digest(source)]*5
    target = root/f"{key}-{engine}.png"
    for index,state in enumerate(trace):
        action = state["action"]
        if action=="open":
            box = state["boxes"]["Open"]
            point = [round(box["x"]+box["width"]/2), round(box["y"]+box["height"]/2)]
            steps.extend([{"pointerMove":point},{"pointerDown":point},{"pointerUp":point}])
        elif action=="outside":
            steps.extend([{"pointerDown":[32,480]},{"pointerUp":[32,480]}])
        else:
            steps.append({"key":action})
        buttons = ["Cancel","Save"] if state["open"] else ["Open","After"]
        checks = [{"inspect":label} for label in buttons]
        if not state["open"]:
            checks.append({"assertHidden":"Cancel"})
        if state["open"]:
            checks.extend({"inspect":{"label":state["title"],"role":role}} for role in ("Dialog","Heading"))
        if index==1:
            checks.append({"screenshot":target.as_posix()})
        if index==1:
            checks.extend([{"assertStyle":{"label":"Save changes?","role":"Heading","fontSize":20,"fontWeight":600}},
                           {"assertStyle":{"label":"Save your changes before closing.","fontSize":14,"fontWeight":400}}])
        checks.append({"assertFocused":state["focus"]})
        if action=="outside":
            for delay, focus in zip((100,400),state["focusHistory"][1:],strict=True):
                checks.extend([{"advanceMs":delay},{"assertFocused":focus}])
        scenario = root/f"{key}-{engine}-{index}.json"
        scenario.write_bytes(json.dumps(steps+checks).encode())
        cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--engine",engine,"--theme",scheme,"--scale",ratio,"--scenario",str(scenario),"--json"]
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        scenario.with_suffix(".trace.json").write_bytes(proc.stdout.encode())
        data = json.loads(proc.stdout)
        if data["ok"]:
            assert [r["action"] for r in data["steps"]]==[next(iter(step)) for step in steps+checks]
            assert all(r["ok"] for r in data["steps"])
        if data.get("engine")!=engine:
            raise RuntimeError(data["diagnostics"])
        events = [e["args"][0] for e in data["events"] if e["name"]=="changed"]
        row = dict(action=action,events=events,ok=data["ok"],buttons={})
        results.append(row)
        if events != [v[0] for v in state["changes"]]:
            report["issues"].append([key,index,"changes",events])
        if not data["ok"]:
            row["failure"]=data["diagnostics"]
            report["issues"].append([key,index,data["diagnostics"][0]["message"]])
        for item in data["steps"]:
            if item["action"]!="inspect" or not item["ok"]:
                continue
            label = item["label"]
            sem = item["semantics"]
            if sem["role"] in ("Dialog","Heading"):
                role = sem["role"]
                row[role] = dict(bounds=item["layoutBounds"],semantics=sem)
                expected = state["boxes"]["fui-DialogSurface" if role=="Dialog" else "fui-DialogTitle"]
                if max(abs(item["layoutBounds"][k]-expected[k]) for k in ("x","y","width","height"))>1:
                    report["issues"].append([key,index,role,"geometry"])
                if role=="Dialog" and sem["ariaModal"] is not True:
                    report["issues"].append([key,index,"modal"])
                if role=="Heading" and (sem["level"]!=2 or not sem["elementId"] or
                        row["Dialog"]["semantics"]["labelledBy"]!=sem["elementId"]):
                    report["issues"].append([key,index,"title relationship"])
                continue
            box = item["bounds"]
            row["buttons"][label]=dict(bounds=box,focused=item["semantics"]["focused"])
            error=max(abs(box[k]-state["boxes"][label][k]) for k in ("x","y","width","height"))
            if error>1:
                report["issues"].append([key,index,label,error])
        if index==1 and any(s["action"]=="screenshot" and s["ok"] for s in data["steps"]):
            images=[Image.open(path).convert("RGB") for path in (source,target)]
            assert all(im.size==(800*scale,600*scale) for im in images)
            row["native"]=digest(target)
            row["changedPixels"]=sum(n for n,rgb in ImageChops.difference(*images).getcolors(800*600*scale*scale) if rgb!=(0,0,0))
            if row["changedPixels"]:
                report["issues"].append([key,index,"pixels",row["changedPixels"]])
            row["samples"]={}
            for part,x,y in (("backdrop",32,480),("surface",400,260),("primary",590,336)):
                pair=[im.getpixel((x*scale,y*scale)) for im in images]
                row["samples"][part]=pair
                if pair[0]!=pair[1]:
                    report["issues"].append([key,index,part,pair])
(root/f"{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
