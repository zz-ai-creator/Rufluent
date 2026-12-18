"""Check card selection, independent focus, ordered changes and exact card pixels."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from card_contract import edges
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/card-choice")
ref = Path("target/card-choice-react.json")
web = json.loads(ref.read_bytes())
entry = Path("examples/cards/Choice.ruvue")
sources = [entry, ref, Path(__file__), Path("tools/reference/card-choice.cjs"),
           Path("tools/reference/card-choice.jsx"), Path("crates/rufluent/components/cards/RCard.ruvue")]
report = dict(engine=engine, cli=digest(Path(cli)), cases={}, issues=[],
              sources={p.name:digest(p) for p in sources})
assert web["version"]=="9.75.0" and set(web["cases"])=={"light-1","light-2","dark-1","dark-2"}
for key,trace in web["cases"].items():
    theme, scale = key.split("-")
    steps, checks = [], []
    assert len(trace)==14
    for i,state in enumerate(trace):
        action = state["action"]
        rows = state["rows"]
        assert len(rows)==4 and all(row["role"]=="group" for row in rows)
        assert state["hashes"]==[digest(root/f"{key}-{i}.png")]*5
        if action in ("Local","Rejected","Locked"):
            row, = [r for r in rows if r["name"]==action]
            pos = [row["x"]+row["width"]/2,row["y"]+row["height"]/2]
            steps.extend([{"pointerMove":pos},{"pointerDown":pos},{"pointerUp":pos}])
        elif action!="rest":
            steps.append({"key":action})
        if i==9:
            steps.append({"assertFocused":"After"})
        for row in rows:
            checks.append((len(steps),i,row))
            steps.append({"inspect":{"role":"Checkbox","label":row["name"]}})
        steps.append({"screenshot":(root/f"{key}-{i}-{engine}.png").as_posix()})
    scenario = root/f"{key}-{engine}.json"
    scenario.write_bytes(json.dumps(steps).encode())
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
           "--scale",scale,"--theme",theme,"--scenario",str(scenario),"--json"]
    proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    scenario.with_suffix(".trace.json").write_bytes(proc.stdout.encode())
    data = json.loads(proc.stdout)
    if proc.returncode or not data["ok"] or len(data["steps"])!=len(steps):
        raise RuntimeError(data["diagnostics"])
    for index,i,row in checks:
        sem = data["steps"][index]["semantics"]
        for prop in ("checked","disabled","focused"):
            if sem[prop]!=row[prop]:
                report["issues"].append([key,i,row["name"],prop,sem[prop],row[prop]])
    expected = []
    previous = []
    sites = {row["name"]:index+1 for index,row in enumerate(trace[0]["rows"])}
    for state in trace:
        assert state["changes"][:len(previous)]==previous
        added = state["changes"][len(previous):]
        if added:
            assert all(request==added[0] for request in added)
            label,value = added[0]
            expected.append((sites[label],"update:selected",[value]))
            expected.extend((sites[name],"selectionChange",[v]) for name,v in added)
        previous = state["changes"]
    ordered = [(event["site"],event["name"],event["args"]) for event in data["events"]]
    if ordered!=expected:
        report["issues"].append([key,"order",ordered,expected])
    changes = [event["args"][0] for event in data["events"] if event["name"]=="selectionChange"]
    if changes!=[value for _,value in trace[-1]["changes"]]:
        report["issues"].append([key,"changes",changes])
    images = []
    for i,state in enumerate(trace):
        native = root/f"{key}-{i}-{engine}.png"
        a,b = [Image.open(p).convert("RGB") for p in (root/f"{key}-{i}.png",native)]
        assert a.size==b.size==(320*int(scale),320*int(scale))
        # Leave the independent, platform-specific tab stop out of the card crop.
        bottom = edges(state["rows"][-1])[3]+8
        diff = ImageChops.difference(a,b).crop((0,0,a.width,round(bottom*int(scale))))
        count = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
        samples = []
        for row in state["rows"]:
            x = round((row["x"]+row["width"]/2)*int(scale))
            y = round(row["y"]*int(scale))
            for offset in (0,1,8):
                point = (x,y+offset*int(scale))
                colors = [im.getpixel(point) for im in (a,b)]
                samples.append(colors)
                if colors[0]!=colors[1]:
                    report["issues"].append([key,i,row["name"],offset,colors])
        images.append(dict(samples=samples,hash=digest(native),pixels=count))
        if count:
            report["issues"].append([key,i,"pixels",count])
    report["cases"][key]=dict(steps=len(steps),changes=changes,ordered=ordered,images=images)
(root/f"{engine}.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),report["issues"][:4])
sys.exit(int(bool(report["issues"])))
