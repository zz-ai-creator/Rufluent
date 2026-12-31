"""Compare keyed PresenceGroup transitions on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from context_regions import add_context_box, frame_regions

from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="presence-group-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads((reference/"light-1.json").read_bytes())["states"]
actions = [state["action"] for state in actions]
assert len(actions) == 12
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["raster"]=="serial" and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list):
                steps.append({"pointerMove":action})
            elif action=="pick":
                steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
            elif i:
                steps.append({"key":action})
            steps.append({"advanceMs": 100})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-providers", path, out / f"{name}.trace.json", *entry)
    data = json.loads(proc.stdout)
    assert "cases" in data, data.get("diagnostics")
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

    instances = {}
    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (580*scale,360*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        assert state["count"] == len(state["boxes"]) == len(state["items"])+1
        roles={"Button":"button","Radio":"radio","Group":"group"}
        controls = [n for n in nodes if n["role"] in roles]
        check("focus", [n["label"] for n in controls if n["focused"]],
              [n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        # Accessible names collapse surrounding whitespace, including NBSP.
        check("AX",sorted((roles[n["role"]],n["label"].strip()) for n in controls),
              sorted((n["role"],n["name"].strip()) for n in state["ax"]))
        rows=sorted((n for n in nodes if (n["elementId"] or "").startswith("item-")),key=lambda n:n["layoutBounds"]["y"])
        check("order",[n["elementId"][5:] for n in rows],[item[0] for item in state["items"]])
        for node,(item,phase,instance) in zip(rows,state["items"]):
            check(item+" identity",node["id"],instances.setdefault(instance,node["id"]))
            check(item+" phase",sum(n["label"]==item+" "+phase for n in nodes),1)
        for j,box in enumerate(state["boxes"]):
            label=box["label"]
            x,y,r,bottom=edges(box)
            add_context_box(regions, label, scale, (x, y, r, bottom))
            matches=[n for n in controls if n["label"]==label or n["elementId"]==label]
            if j:
                matches=rows[j-1:j]
            check(label+" count",len(matches),1)
            if matches:
                geometry(i,label,matches[0]["layoutBounds"],box)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


source = Path("examples/providers/src/Presence.rv")
captures = []
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    captures.extend(run(group, theme+"-matrix", themed_source(source, theme, ("PresenceItem.rv",))))
for job, steps in zip(jobs, captures, strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
