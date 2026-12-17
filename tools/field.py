"""Check field geometry, state colors, label activation and text entry."""
from pathlib import Path
import json
import re
import sys
from PIL import Image, ImageChops
import preview
from evidence import digest

cli,renderer,engine = sys.argv[1:]
root = Path(".local/m10/field")
entry = Path("examples/field/App.ruvue")
reference = json.loads((root/"reference.json").read_text())
files = [*sorted(entry.parent.glob("*.ruvue")),Path("tools/field.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/n for n in ("RTheme.ruvue","RFieldSurface.ruvue","forms/RField.ruvue","forms/RLabel.ruvue")],
         *[Path("tools/reference")/n for n in ("field.jsx","field.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},
              version=reference["version"],browser=reference["browser"],cases={},issues=[])
if reference["version"]!="9.75.0" or set(reference["cases"])!={f"{t}-{r}-{o}" for t in ("light","dark") for r in (1,2) for o in ("vertical","horizontal")}:
    raise ValueError("Unexpected browser reference")


def edges(box):
    return box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]


for key,ref in reference["cases"].items():
    theme,ratio,orientation = key.split("-")
    horizontal = orientation=="horizontal"
    entry = Path("examples/field")/("Horizontal.ruvue" if horizontal else "App.ruvue")
    width = 360 if horizontal else 240
    scale = int(ratio)
    web = root/(key+".png")
    if ref["hashes"]!=[digest(web)]*5 or len(ref["rows"])!=5:
        raise ValueError("Unstable or incomplete reference")
    def run(action,*args):
        command = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
                   "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(command,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data
    native = root/f"{key}-{engine}.png"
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
    edited = root/f"{key}-{engine}-edited.png"
    steps.append({"screenshot":edited.as_posix()})
    scenario = root/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    trace = run("test","--scenario",str(scenario))
    if len(trace["steps"])!=len(steps) or not all(s["ok"] for s in trace["steps"]):
        raise ValueError("Incomplete label actions")
    events = trace["events"]
    if ([e["args"] for e in events]!=[[e["value"]] for e in ref["edits"]]
            or any(e["name"]!="update:modelValue" for e in events)
            or len({e["site"] for e in events})!=5):
        raise ValueError(f"Unexpected field edit sequence {events}")
    nodes = run("tree")["elements"]
    labels = [i for i,n in enumerate(nodes) if n["role"]=="Label"]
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
        indices = dict(root=i-2,label=i,control=editor-3)
        for part in ("hint","message"):
            if row[part]:
                text, = [j for j,n in enumerate(nodes) if n["text"]==row[part]["text"]]
                indices[part] = text-1-int(part=="message" and bool(row["icon"]))
                if part=="message" and row["icon"]:
                    indices["icon"] = text-1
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
    report["cases"][key] = dict(frames=ref["hashes"],native=digest(native),steps=steps[1:-1],edited=digest(edited),events=events,rows=results)
Path(f"catalog/field-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,report["issues"])
sys.exit(int(bool(report["issues"])))
