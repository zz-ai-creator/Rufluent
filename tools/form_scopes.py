"""Compare Context providers on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

from context_regions import add_context_box, frame_regions

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="form-providers-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads((reference/"light-1.json").read_bytes())["states"]
actions = [state["action"] for state in actions]
assert len(actions) == 11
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
            steps.append({"advanceMs": 64})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = subprocess.run([cli, "test", "-p", "rufluent-providers", *entry, "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", path, "--json"], capture_output=True)
    (out / f"{name}.trace.json").write_bytes(proc.stdout)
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
        assert state["counts"] == [1,2] and len(state["boxes"]) == 5
        roles={"Button":"button","Radio":"radio","TextInput":"textbox"}
        controls = [n for n in nodes if n["role"] in roles]
        check("focus", [n["label"] for n in controls if n["focused"]],
              [n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        check("AX",sorted((roles[n["role"]],n["label"]) for n in controls),
              sorted((n["role"],n["name"]) for n in state["ax"]))
        for n in controls:
            label=n["label"]
            ax=next(a for a in state["ax"] if a["name"]==label)
            attrs=ax["attrs"]
            check(label+" disabled", n["disabled"],attrs.get("disabled",False))
            if n["role"]=="TextInput":
                for prop in ("value","description"):
                    check(prop,n[prop],ax.get(prop))
                check("required", n["required"],attrs["required"])
                check("invalid", n["invalid"],attrs["invalid"]=="true")
            if n["role"]=="Radio":
                check(label+" checked",n["checked"],attrs["checked"]=="true")
        for template,box in zip((3,8,13,21,29), state["boxes"],strict=True):
            label=box["label"] or "Input"
            x,y,r,bottom=edges(box)
            add_context_box(regions, label, scale, (x, y, r, bottom))
            matches=[n for n in nodes if n["template"]==template]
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


# The default is read once. Reusing values in descendant scopes must not
# overwrite choices made in the parent or in a regular RadioGroup.
nested = dict(jobs[0],scenario=str(Path("examples/providers/Default.json").resolve()))
steps, = run([nested],"nested","examples/providers/src/Default.rv")
chosen = [sorted(n["label"] for n in step["elements"] if n["role"]=="Radio" and n["checked"])
          for step in steps if step["action"]=="tree"]
assert chosen == [sorted(row) for row in [
    ("PDF","Preview PDF","Export PDF"),
    ("HTML","Preview PDF","Export PDF"),
    ("HTML","Preview HTML","Export PDF"),
    ("PDF","Preview HTML","Export PDF"),
    ("PDF","Preview HTML","Export HTML"),
    ("PDF","Preview PDF","Export HTML"),
]], chosen
report["nested"] = chosen

for job, steps in zip(jobs, run(jobs,"matrix","examples/providers/src/Form.rv"),strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
