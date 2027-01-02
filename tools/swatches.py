"""Compare SwatchPicker on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_regions import add_context_margin, frame_regions
from context_matrix import themed_source
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
sizes = sys.argv[4:] == ["--sizes"]
grid = sys.argv[4:] == ["--grid"]
brand = sys.argv[4:] == ["--brand"]
media = brand or sys.argv[4:] == ["--media"]
assert sizes or media or grid or not sys.argv[4:]
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="swatch-sizes-" if sizes else "swatch-media-" if media else "swatch-grid-" if grid else "swatches-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start","Tab","Tab","ArrowRight","ArrowRight","Space","ArrowLeft","Enter","Home","End","ArrowRight","Tab","ArrowDown","Space","Tab","Shift+Tab",[38,86],"down","up",[134,86],"down","up",[76,40],"down","up"]
if grid: actions = ["start","Tab","Tab","ArrowRight","ArrowDown","Space","ArrowRight","ArrowRight","ArrowUp","Enter","Home","End","ArrowLeft","Tab","Shift+Tab",[39,120],"down","up",[76,40],"down","up"]
if media: actions = ["start","Tab","Tab","ArrowRight","Space","ArrowRight","Enter","ArrowLeft","ArrowLeft","Space","Tab","Shift+Tab",[69,86],"down","up",[102,86],"down","up",[76,40],"down","up"]
if sizes: actions = ["start","Tab","Tab","ArrowRight","Enter","Tab","ArrowRight","Space","Tab","Shift+Tab",[34,82],"down","up",[56,82],"down","up",[40,124],"down","up",[76,40],"down","up"]
if brand: actions.extend([[38,86],"down","up",[134,86],[76,40]])
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        # Older repaint captures tagged only the affected frame.
        if "probe" in web or any("repaint" in s or "repaintKind" in s for s in web["states"]):
            print(f"{key} is a raster diagnostic. Use partial_raster.py or swatch_repaint.py.", file=sys.stderr)
            sys.exit(2)
        assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert web.get("brand", False) == brand
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list): steps.append({"pointerMove":action})
            elif action in ("down","up"):
                pos = actions[i-1 if action=="down" else i-2]
                steps.append({"pointerDown" if action=="down" else "pointerUp":pos})
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-swatches", path, out / f"{name}.trace.json", *entry)
    data = json.loads(proc.stdout)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    for case in data["cases"]:
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and all(s["ok"] for s in result["steps"])
        yield result["steps"]


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(actions)

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (480*scale,520*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        roles = [("Grid","fui-SwatchPicker"),("Row","fui-SwatchPickerRow"),("GridCell","fui-ColorSwatch")] if grid else [("RadioGroup","fui-SwatchPicker"),("Radio","fui-ColorSwatch")]
        for role, cls in [("Button",None), *roles]:
            native=sorted([n for n in nodes if n["role"]==role], key=lambda n:(n["layoutBounds"]["y"],n["layoutBounds"]["x"]))
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            check(role+" names",[n["label"] for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if not cls: continue
            if role=="Grid":
                check("grid dimensions",[(n["rowCount"],n["columnCount"]) for n in native],[(2,2)])
            if role=="Row":
                check("row indices",[n["rowIndex"] for n in native],[0,1])
            if role=="GridCell":
                check("coordinates",[(n["rowIndex"],n["columnIndex"]) for n in native],[(0,0),(0,1),(1,0),(1,1)])
                check("selected",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role=="Radio":
                check("checked",[n["checked"] for n in native],[n["attrs"]["checked"]=="true" for n in web])
            boxes=[b for b in state["boxes"] if b["cls"]==cls or (media and role=="Radio" and b["cls"] in ("fui-ImageSwatch","fui-EmptySwatch"))]
            check(cls,len(native),len(boxes))
            for j,(node,box) in enumerate(zip(native,boxes)):
                label=f"{j}-{box['cls']}"
                geometry(i,label,node["layoutBounds"],box)
                regions[label] = diff.crop(tuple(round(n*scale) for n in edges(box)))
                add_context_margin(regions, label, scale, edges(box))
                if box["cls"]=="fui-ColorSwatch" and not web[j]["attrs"].get("disabled"):
                    region=regions[label]
                    check(label+" center",region.getpixel((region.width//2,region.height//2)),0)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = "Brand" if brand else "Sizes" if sizes else "Grid" if grid else "Media" if media else None
source = Path("examples/swatches/src") / ((entry or "App") + ".rv")
captures = []
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    captures.extend(run(group, theme+"-matrix", themed_source(source, theme, ["bands.svg"] if media else [])))
for job, steps in zip(jobs, captures, strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
