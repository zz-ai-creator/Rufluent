"""Compare the card family with the pinned React layout, action order and painted surfaces."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from evidence import digest
from card_contract import PARTS, edges, geometry, reference
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/cards")
entry = Path("examples/cards/App.ruvue")
ref = Path("target/cards-react.json")
web = reference()
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
components = Path("crates/rufluent/components")
sources = [entry, ref, Path("tools/card_contract.py"), Path("tools/cards.py"), Path("tools/preview.py"),
           components/"RTheme.ruvue", components/"RButton.ruvue",
           *sorted((components/"cards").glob("RCard*.ruvue")),
           *[Path("tools/reference")/p for p in ("cards.jsx","cards.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine, cliSha256=digest(Path(cli)), sources={p.as_posix():digest(p) for p in sources},
              version=web["version"], cases={}, issues=[])


for key, case in web["cases"].items():
    theme, ratio = key.split("-")
    scale = int(ratio)
    original = root/(key+".png")
    assert case["hashes"] == [digest(original)]*5
    native = root/(key+"-"+engine+".png")
    native.unlink(missing_ok=True)
    scenario = native.with_suffix(".json")
    steps = [{"screenshot":native.as_posix()}]
    for row in case["trace"]:
        steps.extend([{"key":row["key"]} if "key" in row else {"click":row["click"]},
                      {"assertFocused":row["focus"]}])
    scenario.write_bytes(json.dumps(steps).encode())
    def run(action, *extra):
        cmd = [cli, action, str(entry), "--backend", "ruvis", "--ruvis-path", renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*extra]
        result = preview.run(cmd, capture_output=True, encoding="utf8", timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"] != engine:
            raise RuntimeError(data["diagnostics"])
        return data
    data = run("test","--scenario",str(scenario))
    assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
    events = [e["args"][0] for e in data["events"] if e["name"]=="pressed"]
    if events != case["trace"][-1]["actions"]:
        report["issues"].append([key,"actions",events])
    nodes = run("tree")["elements"]
    (root/(key+"-"+engine+"-nodes.json")).write_bytes(json.dumps(nodes).encode())
    boxes = {}
    for group, indexes in PARTS.items():
        for part in indexes:
            label = f"part-{part}"
            node, = [n for n in nodes if n.get("elementId")==label]
            boxes[label] = node["layoutBounds"]
    for label in case["boxes"]["content"]:
        buttons = [n for n in nodes if n["role"]=="Button" and n["label"]==label]
        node, = buttons or [n for n in nodes if n["text"]==label]
        boxes[label] = node["layoutBounds"]
    for label, error in geometry(case, boxes).items():
        report["issues"].append([key,label,error])
    images = [Image.open(p).convert("RGB") for p in (original,native)]
    assert all(im.size == (400*scale,480*scale) for im in images)
    dif = ImageChops.difference(*images)
    dif.save(native.with_name(native.stem+"-diff.png"))
    samples = []
    for index, box in enumerate(case["boxes"]["cards"]):
        left,top,right,bottom = edges(box)
        for x,y in [((left+right)/2,top), (left+6,(top+bottom)/2), ((left+right)/2,bottom-1)]:
            values = [im.getpixel((round(x*scale),round(y*scale))) for im in images]
            samples.append(values)
            if values[0]!=values[1]:
                report["issues"].append([key,index,x,y,values])
    report["cases"][key] = dict(boxes=boxes, actions=events, steps=len(steps), samples=samples,
        image=digest(native), changedPixels=sum(n for n,c in dif.getcolors(dif.width*dif.height) if c!=(0,0,0)))
Path(f"target/cards-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
