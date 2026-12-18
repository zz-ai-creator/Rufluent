"""Check field geometry, state colors, label activation and text entry."""
from pathlib import Path
import json
import re
import sys
from PIL import Image, ImageChops
import preview
from evidence import digest
from field_geometry import field_box

cli,renderer,engine = sys.argv[1:]
root = Path("target/field-web")
out = Path("target/field") / engine
out.mkdir(parents=True, exist_ok=True)
entry = Path("examples/field/App.ruvue")
reference = json.loads((root/"reference.json").read_text())
files = [*sorted(entry.parent.glob("*.ruvue")),Path("tools/field.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/n for n in ("RTheme.ruvue","RInput.ruvue","RFieldSurface.ruvue","forms/RField.ruvue","forms/RLabel.ruvue")],
         *[Path("tools/reference")/n for n in ("field.jsx","field.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},
              version=reference["version"],browser=reference["browser"],cases={},issues=[])
if reference["version"]!="9.75.0" or set(reference["cases"])!={f"{t}-{r}-{o}" for t in ("light","dark") for r in (1,2) for o in ("vertical","horizontal")}:
    raise ValueError("Unexpected browser reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


def run(entry, theme, ratio, action,*args):
    command = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
    result = preview.run(command,capture_output=True,encoding="utf8",timeout=150)
    if not result.stdout.strip():
        raise RuntimeError((entry, theme, ratio, result.returncode, result.stderr[-2000:]))
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["engine"]!=engine:
        raise RuntimeError(data["diagnostics"])
    return data


for key,ref in reference["cases"].items():
    theme,ratio,orientation = key.split("-")
    horizontal = orientation=="horizontal"
    entry = Path("examples/field")/("Horizontal.ruvue" if horizontal else "App.ruvue")
    width = 360 if horizontal else 240
    scale = int(ratio)
    web = root/(key+".png")
    if ref["hashes"]!=[digest(web)]*5 or len(ref["rows"])!=5:
        raise ValueError("Unstable or incomplete reference")
    native = out/f"{key}-{engine}.png"
    steps = [{"screenshot":native.as_posix()}]
    for pos,(row,edit) in enumerate(zip(ref["rows"],ref["edits"],strict=True)):
        title = row["label"]["text"].removesuffix("*")
        if row["label"]["text"]!=edit["name"] or edit["value"]!=chr(65+pos):
            raise ValueError("Browser label focus failed")
        for part in ("message","hint"):
            if row[part]:
                color = bytes(map(int,re.findall(r"\d+",row[part]["color"]))).hex()
                steps.append({"assertStyle":{"label":row[part]["text"],"color":"#"+color,"fontSize":12}})
        steps.extend([{"clipboard":""},{"clickAt":[row["label"]["x"]+4,row["label"]["y"]+10]},
                      {"type":edit["value"]},{"key":"Control+a"},{"key":"Control+c"},
                      {"assertClipboard":edit["value"]},{"key":"ArrowRight"}])
    edited = out/f"{key}-{engine}-edited.png"
    steps.append({"screenshot":edited.as_posix()})
    scenario = out/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    trace = run(entry, theme, ratio, "test","--scenario",str(scenario))
    (out / f"{key}-trace.json").write_bytes(json.dumps(trace).encode())
    if len(trace["steps"])!=len(steps) or not all(s["ok"] for s in trace["steps"]):
        raise ValueError("Incomplete label actions")
    events = trace["events"]
    if ([e["args"] for e in events]!=[[e["value"]] for e in ref["edits"]]
            or any(e["name"]!="update:modelValue" for e in events)
            or len({e["site"] for e in events})!=5):
        raise ValueError(f"Unexpected field edit sequence {events}")
    nodes = run(entry, theme, ratio, "tree")["elements"]
    (out / f"{key}-tree.json").write_bytes(json.dumps(nodes).encode())
    labels = [i for i,n in enumerate(nodes) if n["role"]=="Label"]
    assert len(labels) == 5
    assert len([n for n in nodes if n["role"] == "Alert"]) == 2
    assert len({n["elementId"] for n in nodes if n["elementId"]}) == sum(bool(n["elementId"]) for n in nodes)
    images = [Image.open(p).convert("RGB") for p in (web,native)]
    if any(im.size!=(width*scale,480*scale) for im in images):
        raise ValueError("Wrong viewport")
    after = Image.open(edited).convert("RGB")
    results = []
    for i,row in zip(labels,ref["rows"],strict=True):
        title = row["label"]["text"].removesuffix("*")
        editor, = [j for j,n in enumerate(nodes) if n["role"]=="TextInput" and n["label"]==title]
        if nodes[i]["label"]!=title or nodes[editor]["invalid"]!=(title=="Account"):
            report["issues"].append([key,title,"semantics"])
        control = nodes[editor]
        ids = (control["describedBy"] or "").split()
        linked = [next(n for n in nodes if n["elementId"] == value) for value in ids]
        actual = dict(linked=bool(control["elementId"]) and nodes[i]["labelFor"] == control["elementId"],
                      required=control["required"], invalid=control["invalid"],
                      description=control["description"], alert=any(n["role"] == "Alert" for n in linked))
        if actual != row["semantics"]:
            report["issues"].append([key, title, "relations", actual, row["semantics"]])
        if actual["alert"]:
            assert linked[0]["role"] == "Alert" and linked[0]["label"] == row["message"]["text"]
        surface = field_box(nodes, editor)
        indices = dict(root=i-2,label=i,control=next(j for j in range(editor-1,i,-1) if nodes[j]["bounds"] == surface))
        for part in ("hint","message"):
            if row[part]:
                text, = [j for j,n in enumerate(nodes) if n["text"]==row[part]["text"]]
                indices[part] = text-1-int(part=="message")-int(part=="message" and bool(row["icon"]))
                if part=="message" and row["icon"]:
                    indices["icon"] = text-2
                    assert nodes[text-2]["accessibilityHidden"]
        boxes = {}
        for part,index in indices.items():
            box = nodes[index]["bounds"]
            error = max(abs(a-b) for a,b in zip(edges(box),edges(row[part])))
            boxes[part] = dict(actual=box,error=error)
            if error>1:
                report["issues"].append([key,title,part,error])
        x,y,r,b = edges(row["control"])
        content = tuple(round(v*scale) for v in (x+5,y+4,r-5,b-4))
        if not ImageChops.difference(images[1].crop(content),after.crop(content)).getbbox():
            report["issues"].append([key,title,"missing edited text"])
        samples = [[im.getpixel((int((x+r)*scale/2),int(py))) for im in images]
                   for py in (y*scale,(y+b)*scale/2,b*scale-1)]
        if any(a!=b for a,b in samples):
            report["issues"].append([key,title,"control",samples])
        diff = ImageChops.difference(*[im.crop(tuple(round(v*scale) for v in edges(row["root"]))) for im in images])
        results.append(dict(reference=row,boxes=boxes,samples=samples,
                            changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))))
    whole = ImageChops.difference(*images)
    pixels = sum(n for n,c in whole.getcolors(whole.width*whole.height) if any(c))
    if pixels:
        report["issues"].append([key, "pixels", pixels])
    report["cases"][key] = dict(changedPixels=pixels,frames=ref["hashes"],native=digest(native),steps=steps[1:-1],edited=digest(edited),events=events,rows=results)
entry = Path("examples/field/Validation.ruvue")
target = {"label": "Alias", "role": "TextInput"}
alert = {"label": "Enter an alias", "role": "Alert"}
steps = [{"click": "Toggle field"}, {"inspect": target}, {"inspect": alert},
         {"key": "Tab"}, {"assertFocused": target}, {"type": "A"}, {"inspect": target},
         {"assertVisible": "Alias accepted"}, {"key": "Backspace"}, {"inspect": target},
         {"inspect": alert}, {"click": "Toggle field"},
         {"assertHidden": "Alias"}, {"assertHidden": "Enter an alias"},
         {"click": "Toggle field"}, {"inspect": target},
         {"inspect": alert}, {"key": "Tab"}, {"assertFocused": target}]
scenario = (out/"validation.json").resolve()
scenario.write_bytes(json.dumps(steps).encode())
report["validation"] = {}
for theme in ("light", "dark"):
    for ratio in ("1", "2"):
        key = f"{theme}-{ratio}"
        trace = run(entry, theme, ratio, "test", "--scenario", str(scenario))
        (out/f"validation-{key}.json").write_bytes(json.dumps(trace).encode())
        if len(trace["steps"]) != len(steps) or not all(step["ok"] for step in trace["steps"]):
            raise ValueError(("Incomplete validation trace", key))
        for index, expected in zip((1, 6, 9), reference["live"], strict=True):
            state = trace["steps"][index]["semantics"]
            for prop in ("focused", "invalid", "required", "value", "description"):
                if state[prop] != expected[prop]:
                    raise ValueError((key, index, prop, state[prop], expected[prop]))
        restored = trace["steps"][15]["semantics"]
        for prop in ("value", "description", "invalid", "required", "accessibilityHidden"):
            if restored[prop] != trace["steps"][1]["semantics"][prop]:
                raise ValueError(("Restored field", key, prop, restored))
        for index in (2, 10, 16):
            state = trace["steps"][index]["semantics"]
            if state["accessibilityHidden"] or state["role"] != "Alert" or state["name"] != alert["label"]:
                raise ValueError((key, index, state))
        report["validation"][key] = digest(out/f"validation-{key}.json")
(out/"report.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
