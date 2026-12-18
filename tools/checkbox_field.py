"""Compare Field and Checkbox interaction against stable React states."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine,mode = sys.argv[1:]
if mode not in ("binary","mixed"):
    raise ValueError("Unknown checkbox state")
entry = Path("examples/checkbox-field")/("Mixed.ruvue" if mode=="mixed" else "App.ruvue")
root = Path("target/checkbox")/mode
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Permissions.ruvue"),Path("tools/checkbox_field.py"),Path("tools/preview.py"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("crates/rufluent/components/forms")/n for n in ("RLabel.ruvue","RField.ruvue","RCheckbox.ruvue")],
         *[Path("tools/reference")/n for n in ("mixed.cjs","mixed.jsx","stable.cjs","package-lock.json")]]
report = dict(version=web["version"],browser=web["browser"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Unexpected reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


for key,states in web["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    def run(action,steps=None):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete scenario")
        return data
    tab = web["keyboard"][key]
    web_tab = root/f"{key}-tab.png"
    if not tab["focused"] or tab["hashes"] != [digest(web_tab)] * 5:
        raise ValueError("Incomplete keyboard reference")
    native_tab = root/f"{key}-tab-{engine}.png"
    sequence = [{"key":"Tab"}, {"assertFocused":"Access"}, {"inspect":"Access"},
                {"screenshot":native_tab.as_posix()}, {"key":"Enter"},
                {"assertSemantics":{"label":"Access","role":"Checkbox","checked":states["rest"]["rows"][0]["checked"]}},
                {"key":"Tab"}, {"assertFocused":"Large"}, {"key":"Shift+Tab"}, {"assertFocused":"Access"}]
    keyboard = run("test",sequence)
    if keyboard["events"] or not all(s["ok"] for s in keyboard["steps"]):
        raise ValueError("Unexpected keyboard activation")
    (root/f"{key}-{engine}-keyboard.json").write_bytes(json.dumps(keyboard).encode())
    info = keyboard["steps"][2]
    box = info["layoutBounds"]
    delta = max(abs(a-b) for a,b in zip(edges(tab["box"]),edges(box)))
    if delta > 1:
        report["issues"].append([key,"tab","geometry",delta])
    diff = ImageChops.difference(Image.open(native_tab).convert("RGB"),Image.open(web_tab).convert("RGB"))
    pixels = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
    if pixels:
        report["issues"].append([key,"tab","pixels",pixels])
    x,y,right,bottom = (round(v*scale) for v in edges(tab["box"]))
    points = [(u,v) for i in range(1,2*scale+1) for u,v in (
        ((x+right)//2,y-i), ((x+right)//2,bottom+i-1), (x-i,(y+bottom)//2), (right+i-1,(y+bottom)//2))]
    for file in (web_tab, native_tab):
        with Image.open(file) as frame:
            ink = (0,0,0) if theme=="light" else (255,255,255)
            if any(frame.getpixel(point)[:3]!=ink for point in points):
                report["issues"].append([key,"tab","outline",file.name])
    report.setdefault("keyboard",{})[key] = dict(box=box,error=delta,changedPixels=pixels,sha256=digest(native_tab))
    steps = []
    label_index = None
    out = report["cases"][key] = {}
    names = ["Access","Locked","Large","Round"]
    for name,state in states.items():
        if state["hashes"]!=[digest(root/f"{key}-{name}.png")]*5:
            raise ValueError("Unstable browser frames")
        if name=="hover":
            steps.append({"hover":"Access"})
        elif name=="press":
            steps.append({"press":"Access"})
        elif name=="checked":
            steps.extend([{"release":"Access"},{"pointerMove":[1,1]}])
        elif name=="space":
            steps.append({"key":"Space"})
        elif name=="field":
            label = run("test", [{"inspect":"Permissions"}])["steps"][0]
            assert label["semantics"]["role"] == "Label"
            box = label["bounds"]
            point = [round(box[a]+box[b]/2) for a,b in (("x","width"),("y","height"))]
            label_index = len(steps)
            steps.extend([{"pointerDown":point}, {"pointerUp":point}])
        elif name=="locked":
            box = state["rows"][1]
            pt = [round(box["x"]+box["width"]/2),round(box["y"]+box["height"]/2)]
            steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt}])
        path = root/f"{key}-{name}-{engine}.png"
        steps.append({"inspect":"Access"})
        steps.append({"screenshot":path.as_posix()})
        data = run("test",steps)
        current = data["steps"][-2]["semantics"]
        if current["description"] != " ".join(state["rows"][0]["descriptions"]):
            raise ValueError(("Incorrect field description",key,name,current))
        events = [[e["name"],e["args"]] for e in data["events"]]
        expected = [["update:mixed",[False]]] if mode=="mixed" and state["changes"] else []
        expected += [[event,[v]] for v in state["changes"] for event in ("update:modelValue","change")]
        if events!=expected:
            report["issues"].append([key,name,"events",events])
        images = [Image.open(file).convert("RGB") for file in (root/f"{key}-{name}.png",path)]
        if any(im.size!=(360*scale,360*scale) for im in images):
            raise ValueError("Incorrect viewport")
        if name=="rest":
            nodes = run("tree")["elements"]
            tracks = [nodes[i+1]["layoutBounds"] for i,n in enumerate(nodes) if n["role"]=="Checkbox"]
        comparisons = []
        semantics = []
        for label,row,track in zip(names,state["rows"],tracks,strict=True):
            delta = max(abs(a-b) for a,b in zip(edges(row),edges(track)))
            checks = []
            for im,box in zip(images,(row,track)):
                x,y,r,b = [round(v*scale) for v in edges(box)]
                checks.append([im.getpixel(((x+r)//2,y)),im.getpixel(((x+r)//2,(y+b)//2))])
            if delta>1 or checks[0]!=checks[1]:
                report["issues"].append([key,name,label,delta,checks])
            crop = tuple(round(v*scale) for v in edges(row["textBox"]))
            text = ImageChops.difference(*(im.crop(crop) for im in images))
            text_pixels = sum(n for n,c in text.getcolors(text.width*text.height) if any(c))
            if text_pixels:
                report["issues"].append([key,name,"text",label,text_pixels])
            comparisons.append(dict(box=track,error=delta,colors=checks,textPixels=text_pixels))
            semantics.append({"assertSemantics":dict(label=label,role="Checkbox",disabled=row["disabled"],
                         focused=row["focused"],checked=row["checked"],
                         required=row["required"],invalid=row["invalid"]=="true")})
        steps.extend(semantics)
        diff = ImageChops.difference(*images)
        out[name] = dict(reference=state,inspected=current,semantics=semantics,events=events,comparisons=comparisons,
                         changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
        if out[name]["changedPixels"]:
            report["issues"].append([key,name,"pixels",out[name]["changedPixels"]])
    trace = run("test",steps)
    (root/f"{key}-{engine}-trace.json").write_bytes(json.dumps(trace).encode())
    assert label_index is not None
    # Repeat the full original trace. Separate paths protect pointer artifacts from overwrites.
    named = steps[:label_index] + [{"click":"Permissions"}] + steps[label_index+2:]
    named = [{"screenshot":step["screenshot"].replace(".png","-named.png")}
             if "screenshot" in step else step for step in named]
    activation = report.setdefault("activation", {})
    try:
        trace = run("test",named)
    except RuntimeError as error:
        details = error.args[0]
        if not isinstance(details, list) or not details or details[0].get("action") != "click":
            raise
        activation[key] = dict(named=False, pointer=True, diagnostics=details)
    else:
        actual = [[e["name"],e["args"]] for e in trace["events"]]
        activation[key] = dict(named=actual==expected, pointer=True, events=actual)
Path(f"target/checkbox/{mode}/{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,mode,len(report["issues"]),report["issues"][:3])
failed = [key for key,item in report["activation"].items() if not item["named"]]
print("Named label failures", failed)
sys.exit(int(bool(report["issues"] or failed)))
