"""Compare ToggleButton states and keyboard transitions with Fluent UI React."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
import preview
from evidence import digest

cli, renderer, engine = sys.argv[1:]
app = Path("examples/button")
web = Path("target/toggle-web")
out = Path("target/toggle") / engine
out.mkdir(parents=True, exist_ok=True)
reference = json.loads((web/"reference.json").read_bytes())
assert reference["version"]=="9.75.0" and set(reference["cases"])=={"light-1","light-2","dark-1","dark-2"}
report = dict(cli=digest(Path(cli)), engine=engine, cases={}, issues=[], sources={})
for file in ("lib.rs","Toggle.ruvue","Chevron.ruvue","Cargo.toml"):
    source = app / file
    target = out / ("App.ruvue" if file=="Toggle.ruvue" else file)
    target.write_bytes(source.read_bytes().replace(b"../../crates/", b"../../../crates/"))
    report["sources"][source.as_posix()] = digest(source)
for file in ("crates/rufluent/components/button.css","crates/rufluent/components/forms/RToggleButton.ruvue",
             "tools/reference/toggle.jsx","tools/reference/toggle.cjs","tools/toggle.py"):
    report["sources"][file] = digest(Path(file))

for key, states in reference["cases"].items():
    theme,scale = key.split("-")
    assert len(states)==30
    steps = []
    indices = []
    for i, state in enumerate(states):
        assert len(state["rows"])==13 and state["hashes"]==[digest(web/f"{key}-{i}.png")]*5
        action = state["action"]
        if state["point"] is not None:
            steps.append({action:state["point"]})
        elif action=="cancel":
            steps.extend([{"keyDown":"Space"},{"key":"Tab"},{"assertFocused":"Fixed"},{"keyUp":"Space"},
                          {"assertSemantics":{"label":"Pin","ariaPressed":True}},
                          {"assertSemantics":{"label":"Fixed","ariaPressed":False}}])
        elif action in ("SpaceDown","SpaceUp"):
            steps.append({"key"+action[5:]:"Space"})
        elif action!="rest":
            steps.append({"key":action})
        indices.append(len(steps))
        steps.extend({"inspect":row["label"]} for row in state["rows"])
        steps.append({"screenshot":(out/f"{key}-{i}.png").as_posix()})
    scenario = out/f"{key}-steps.json"
    scenario.write_bytes(json.dumps(steps).encode())
    cmd = [cli,"test",str(out/"App.ruvue"),"--backend","ruvis","--ruvis-path",renderer,
           "--engine",engine,"--theme",theme,"--scale",scale,"--scenario",str(scenario),"--json"]
    result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=180)
    (out/f"{key}.json").write_bytes(result.stdout.encode())
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["engine"]!=engine:
        raise RuntimeError(data.get("diagnostics",[]))
    assert len(data["steps"])==len(steps) and all(s["ok"] for s in data["steps"])
    frames = []
    for i,(state,index) in enumerate(zip(states,indices,strict=True)):
        rows = []
        for j,row in enumerate(state["rows"]):
            item = data["steps"][index+j]
            sem = item["semantics"]
            name = row["label"]
            if (sem["name"]!=name or sem["role"]!="Button" or sem["accessibilityHidden"]
                    or sem["ariaPressed"]!=row["checked"] or sem["focused"]!=row["focus"]
                    or sem["disabled"]!=row["disabled"]):
                report["issues"].append([key,i,name,"semantics",sem])
            if name=="Save" and state["point"] is None and sem["pressed"]!=(state["action"]=="SpaceDown"):
                report["issues"].append([key,i,name,"transient-pressed",sem["pressed"]])
            error = max(abs(item["bounds"][k]-v) for k,v in row["box"].items())
            if error>1:
                report["issues"].append([key,i,name,"geometry",error])
            rows.append(dict(name=name,error=error,checked=sem["ariaPressed"],focused=sem["focused"]))
        png = f"{key}-{i}.png"
        images = [Image.open(root/png).convert("RGB") for root in (web,out)]
        assert all(im.size==(240*int(scale),600*int(scale)) for im in images)
        diff = ImageChops.difference(*images)
        changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
        for row in state["rows"]:
            b = row["box"]
            x = round((b["x"]+b["width"]/2)*int(scale))
            top = round(b["y"]*int(scale))
            for y in range(top,top+int(scale)*3):
                if images[0].getpixel((x,y))!=images[1].getpixel((x,y)):
                    report["issues"].append([key,i,row["label"],"top",y])
        if changed:
            report["issues"].append([key,i,"pixels",changed])
            diff.save(out/f"{key}-{i}-diff.png")
        frames.append(dict(rows=rows,changed=changed,hash=digest(out/png)))
    events = [(e["name"],e["args"]) for e in data["events"]]
    expected = []
    for name,before in states[-1]["events"]:
        expected.extend([("pressed",[name]),("update:checked",[not before])])
    if events!=expected:
        report["issues"].append([key,"activation",events,expected])
    report["cases"][key]=dict(frames=frames,events=events,steps=len(steps))
(out/"report.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),str(report["issues"][:2])[:250])
sys.exit(int(bool(report["issues"])))
