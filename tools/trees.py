"""Compare nested Tree on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from context_regions import add_context_margin, frame_regions
import ruvis_pin
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = sys.argv[4] if len(sys.argv)==5 else "--medium"
assert mode in ("--medium", "--small", "--controlled", "--persona", "--persona-small", "--multiple","--single","--locked","--flat","--flat-small","--reset","--shared") and len(sys.argv) <= 5
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="tree-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
persona = mode.startswith("--persona")
y = {"--persona":96, "--persona-small":94, "--flat-small":80,"--small":80}.get(mode,84)
actions = ["start", "Tab", "Tab", "ArrowRight", "ArrowRight", "ArrowDown", "ArrowRight",
           "ArrowRight", "ArrowDown", "ArrowLeft", "ArrowLeft", "ArrowLeft", "End", "Home",
           "Enter", "Space", "Tab", "Shift+Tab", [166,y], "down", "up", [32,y], "down",
           "up", [405,535 if persona else 395], "ArrowDown", "Home"]
selection = mode in ("--multiple","--single","--locked")
if selection:
    actions = ["start","Tab","Tab","Space","ArrowDown","Space","ArrowDown","ArrowRight",
               "Space","Space","End","Space","Tab","Shift+Tab",[84,118],"down","up",
               [60,84],"down","up",[60,254],"down","up",[405,395],"ArrowUp","Home","Tab"]
if mode in ("--reset","--shared"):
    actions = ["start","Tab","Tab","ArrowDown","Tab","Shift+Tab",[115,120],"down","up","ArrowRight","ArrowDown","Home","End","Tab","Shift+Tab"]
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web.get("mode",mode if mode in ("--reset","--shared") else None)==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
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
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    env = ruvis_pin.environment(renderer)
    proc = subprocess.run([cli, "test", "-p", "rufluent-tree", *entry, "--engine", "native",
                           *ruvis_pin.renderer_args(renderer), "--matrix", path, "--json"],
                          env=env, capture_output=True)
    trace = out / f"{name}.trace.json"
    trace.write_bytes(proc.stdout)
    (out / f"{name}.stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert "cases" in data, data.get("diagnostics",out)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    ruvis_pin.record_hosts(data, renderer, env, out / f"{name}.pin.json", trace)
    for case in data["cases"]:
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and all(s["ok"] for s in result["steps"])
        yield result["steps"]


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[], pixelCounts=[])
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
            assert a.size == b.size == (440*scale,(560 if persona else 420)*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        counts = {}
        metrics["pixelCounts"].append(counts)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        if mode not in ("--reset","--shared"):
            check("history", [n["label"] for n in nodes if (n["label"] or "").startswith("Requests ")], [state["history"]])
        ax = state["ax"]
        expected = [e["name"] for e in ax if e["attrs"].get("focused")]
        check("focus", [n["label"] for n in nodes if n["focused"]], expected)
        check("focus role", [n["role"].lower() for n in nodes if n["focused"]],
              [e["role"] for e in ax if e["attrs"].get("focused")])
        check("buttons", [n["label"] for n in sorted(nodes, key=lambda node: node["template"]) if n["role"] == "Button"],
              [e["name"] for e in ax if e["role"] == "button"])
        items = {e["name"]: e["attrs"] for e in ax if e["role"] == "treeitem"}
        check("items", sorted(n["label"] or "" for n in nodes if n["role"] == "TreeItem"), sorted(items))
        ordered = sorted(nodes, key=lambda el: el["template"])
        roles = {"tree": "Tree", "treeitem": "TreeItem", "group": "Group"}
        boxes = [n for n in ordered if n["role"] in roles.values()]
        check("structure", [b["role"] for b in boxes], [roles[b["role"]] for b in state["boxes"] if b["role"] in roles])
        idx = 0
        for j, box in enumerate(state["boxes"]):
            role = "layout" if box.get("cls") == "fui-TreeItemLayout" else box["role"]
            tag = f"{j}-{role}"
            if role == "layout":
                # The first element child is the item layout, before the optional subgroup.
                n = ordered[ordered.index(boxes[idx-1])+1] if 0 < idx <= len(boxes) else None
            else:
                n = boxes[idx] if idx < len(boxes) else None
                idx += 1
            if n is not None:
                geometry(i, tag, n["layoutBounds"], box)
                if role == "treeitem":
                    attr = items.get(n["label"], {})
                    check(tag+" level", n["level"], attr.get("level"))
                    if mode.startswith("--flat"):
                        check(tag+" position", n["posInSet"], int(box["attrs"]["aria-posinset"]))
                        check(tag+" set size", n["setSize"], int(box["attrs"]["aria-setsize"]))
                    else:
                        check(tag+" position", n["posInSet"], None)
                        check(tag+" set size", n["setSize"], None)
                    check(tag+" expanded", n["expanded"], attr.get("expanded"))
                    check(tag+" selected attribute", n["selected"], attr.get("selected") if mode=="--single" else None)
                    if not selection:
                        check(tag+" implicit selection", n["focused"], attr.get("selected"))
                    if selection and mode!="--single":
                        check(tag+" checked",str(n["checked"]).lower(),attr.get("checked"))
                elif role == "group":
                    check(tag+" name", n["label"] or "", "")
                elif role == "tree":
                    check(tag+" name", n["label"], box["label"] if mode in ("--reset","--shared") else next(e["name"] for e in ax if e["role"]=="tree"))
            else:
                report["issues"].append([key, i, tag, "missing"])
            x,y,r,b = edges(box)
            regions[tag] = diff.crop(tuple(round(v*scale) for v in (x-2,y-2,r+2,b+2)))
            add_context_margin(regions, tag, scale, (x,y,r,b))
        if selection:
            check("multi",boxes[0]["ariaMultiselectable"],None if mode=="--single" else True)
            choice = "Radio" if mode=="--single" else "Checkbox"
            positions = [j for j,n in enumerate(ordered) if n["role"]==choice]
            check("names",sorted(ordered[j]["label"] for j in positions),
                  sorted(e["name"] for e in ax if e["role"]==choice.lower()))
            assert len(positions)*2==len(state["selectors"])
            for j,part in enumerate(state["selectors"]):
                tag = f"{j}-{part['cls']}"
                node = ordered[positions[j//2]+j%2]
                if j%2==0:
                    check(tag+" checked",node["checked"],part["checked"])
                    check(tag+" focused",node["focused"],part["focus"])
                geometry(i,tag,node["layoutBounds"],part)
                x,y,r,b = edges(part)
                regions[tag] = diff.crop(tuple(round(v*scale) for v in (x-2,y-2,r+2,b+2)))
                add_context_margin(regions, tag, scale, (x,y,r,b))
        if persona:
            pics = [j for j,n in enumerate(ordered) if n["role"] == "Image"]
            check("image count",len(pics),len(items))
            for j,part in enumerate(state["parts"]):
                cls = part["cls"]
                tag = f"{j}-{cls}"
                if cls == "fui-Avatar":
                    pos = pics.pop(0)
                    check(tag+" hidden",ordered[pos]["accessibilityHidden"],True)
                elif cls.endswith("__media"):
                    pos = pics[0]-1
                else:
                    pos = next(k for k,n in enumerate(ordered) if n["type"]=="text" and n["label"]==part["text"])-1
                geometry(i,tag,ordered[pos]["layoutBounds"],part)
                x,y,r,b = edges(part)
                regions[tag] = diff.crop(tuple(round(v*scale) for v in (x-2,y-2,r+2,b+2)))
                add_context_margin(regions, tag, scale, (x,y,r,b))
        for name, region in regions.items():
            histogram = region.histogram()
            over = sum(histogram[9:])
            counts[name] = dict(exact=sum(histogram[1:]), total=region.width * region.height)
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


fixture = mode[2:].title() if selection else {"--shared":"Shared","--reset":"Reset","--flat":"Flat","--flat-small":"FlatSmall","--medium":"", "--small":"Small", "--controlled":"Controlled","--persona":"Persona","--persona-small":"PersonaSmall"}[mode]
entry = [f"examples/tree/src/{fixture}.rv"] if fixture else []
for job, steps in zip(jobs, run(jobs,"matrix",*entry), strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
