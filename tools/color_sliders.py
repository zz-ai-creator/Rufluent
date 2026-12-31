"""Compare color sliders on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = sys.argv[4] if len(sys.argv)==5 else "--accepted"
assert mode in ("--accepted","--locked","--vertical","--standalone","--alpha","--area","--area-locked","--area-keys") and len(sys.argv) <= 5
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="color-sliders-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start","Tab","Tab","ArrowRight","Home","End","ArrowLeft","Tab","ArrowDown","End","Home",
           "Tab","ArrowRight","Home","End","Tab","Shift+Tab",[174,88],"down","up",[103,124],"down","up",
           [245,160],"down","up",[355,297]]
if mode=="--vertical":
    actions[17],actions[20],actions[23] = [34,222],[70,293],[106,151]
area = mode.startswith("--area")
if area:
    actions = ["start","Tab","Tab","ArrowRight","ArrowDown","Tab","Shift+Tab","ArrowUp","ArrowLeft",
               "Shift+Tab","Tab","Home","End","Tab",[174,222],"down",[99,147],[345,55],[12,386],[249,297],"up",
               [174,222],"down","up","Shift+Tab","ArrowDown","Tab"]
if mode=="--area-keys":
    actions = ["start","Tab","Tab","Home","ArrowLeft","End","ArrowRight","ArrowUp","Tab",
               "Home","ArrowDown","End","ArrowUp","ArrowLeft","Shift+Tab","ArrowDown","Tab","Tab",
               "Shift+Tab","ArrowRight","Shift+Tab","Shift+Tab","Tab"]
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["raster"]=="serial" and web["mode"]==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert [s["action"] for s in web["states"]] == actions
        if mode=="--alpha":
            assert web["blocked"] and all(url.endswith("/transparent-pattern.png") for url in web["blocked"])
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list): steps.append({"pointerMove":action})
            elif action in ("down","up"):
                pos = next(v for v in reversed(actions[:i]) if isinstance(v,list))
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
    proc = run_matrix(cli, renderer, "rufluent-color-sliders", path, out / f"{name}.trace.json", *entry)
    data = json.loads(proc.stdout)
    assert "cases" in data, data.get("diagnostics",out)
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
            assert a.size == b.size == (380*scale,(500 if area or mode=="--vertical" else 320)*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history", [n["label"] for n in nodes if (n["label"] or "").startswith("HSV ")], [state["history"]])
        ax = state["ax"]
        check("focus",[n["label"] for n in nodes if n["focused"]],
              [e["name"] for e in ax if e["attrs"].get("focused")])
        ordered = sorted((n for n in nodes if n["template"] is not None),key=lambda n:n["template"])
        group = [j for j,n in enumerate(ordered) if n["role"]=="Group"]
        if area:
            group = [j-1 for j,n in enumerate(ordered) if n["role"]=="Slider"]
            assert len(group)==2
            thumb = group[0]-1  # the rim pseudo-element precedes inputX
            # The two gradient layers are anonymous in the browser.
            index = [thumb-4,thumb-3,thumb,thumb+2,thumb+3]
        else:
            assert len(group)==3
            index = [group[0]-1]
        sliders = [e for e in ax if e["role"]=="slider"]
        for j,expected in zip(group,sliders,strict=True):
            if not area: index.extend(range(j,j+4))
            node = ordered[j+1]
            tag = expected["name"]
            if not area: check(tag+" group",ordered[j]["label"] or "", "")
            check(tag+" role",node["role"],"Slider")
            check(tag+" label",node["label"],tag)
            check(tag+" value",node["valueNow"],expected["value"])
            if area:
                check(tag+" DOM orientation",node.get("ariaOrientation"),"vertical" if j == group[1] else None)
            for field in ("valueMin","valueMax","orientation"):
                check(tag+" "+field,node[field],expected["attrs"][field.lower()])
        for j,(pos, box) in enumerate(zip(index,state["boxes"],strict=True)):
            tag=f"{j}-{box['cls']}"
            # Chrome measures the translated thumb. The native bounds enclose its painted pixels.
            field = "bounds" if box["cls"].endswith("__thumb") or (area and j>=3) else "layoutBounds"
            geometry(i,tag,ordered[pos][field],box)
            x,y,r,b = edges(box)
            regions[tag] = diff.crop(tuple(round(v*scale) for v in (x-3,y-3,r+3,b+3)))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


fixture = {"--locked":"Locked", "--vertical":"Vertical", "--standalone":"Standalone","--alpha":"Alpha","--area":"Area","--area-locked":"AreaLocked","--area-keys":"Area"}.get(mode,"")
source = Path("examples/color-sliders/src") / ((fixture or "App") + ".rv")
captures = []
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    captures.extend(run(group, theme+"-matrix", themed_source(source, theme)))
for job, steps in zip(jobs, captures, strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
