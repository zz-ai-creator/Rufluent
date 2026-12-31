"""Compare Overflow on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import with_theme
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = sys.argv[4]
assert mode in ("--start", "--end", "--reorder", "--vertical")
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="overflow-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads((reference/"light-1.json").read_bytes())["states"]
actions = [state["action"] for state in actions]
assert len(actions) == (12 if mode=="--reorder" else 14)
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web.get("scenario","--basic")==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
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
            steps.append({"advanceMs": 64})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-overflow", path, out / f"{name}.trace.json", *entry)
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

    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (580*scale,(440 if mode=="--vertical" else 260)*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        visible = [b for b in state["boxes"] if b["width"] and b["height"]]
        controls = [n for n in nodes if n["role"]=="Button"]
        check("focus", [n["label"] for n in controls if n["focused"]],
              [n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        check("order", [n["label"] for n in sorted(controls,key=lambda n:(n["bounds"]["y"],n["bounds"]["x"]))],
              [b["label"] for b in visible if b["label"] not in ("rail","rule")])
        check("AX", sorted(n["label"] for n in controls),sorted(n["name"] for n in state["ax"] if n["role"]=="button"))
        for box in visible:
            label=box["label"]
            x,y,r,bottom=edges(box)
            regions[label]=diff.crop(tuple(round(v*scale) for v in (x-3,y-3,r+3,bottom+3)))
            if label=="rail":
                matches=[n for n in nodes if (n["elementId"] or "").startswith("strip-")]
            elif label=="rule":
                matches=[n for n in nodes if n["elementId"]=="overflow-rule"]
            else:
                matches=[n for n in controls if n["label"]==label]
            check(label+" count",len(matches),1)
            if matches:
                geometry(i,label,matches[0]["bounds"],box)
        check("divider",any(n["elementId"]=="overflow-rule" for n in nodes),any(b["label"]=="rule" for b in visible))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = {"--vertical":"Vertical","--start":"Start"}.get(mode,"App")
source = Path("examples/overflow/src") / f"{entry}.rv"
template = source.read_bytes()
rule = b'<div class="rule"/>'
assert template.count(rule) == 1
for theme in ("light", "dark"):
    data = with_theme(template, theme).replace(rule, b'<div id="overflow-rule" class="rule"/>')
    fixture = source.parents[1] / "target/contexts" / hashlib.sha256(data).hexdigest() / source.name
    fixture.parent.mkdir(parents=True, exist_ok=True)
    if not fixture.exists():
        fixture.write_bytes(data)
    assert fixture.read_bytes() == data
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    for job, steps in zip(group, run(group,theme+"-matrix",fixture.as_posix()),strict=True):
        compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
