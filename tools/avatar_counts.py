"""Compare AvatarGroupPopover sizes on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_regions import add_context_margin, frame_regions
from context_matrix import provider_pairs
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="avatar-counts-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["Tab"]+["Enter"]*12
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert web["states"][0]["row"] == web["states"][-1]["row"]
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            steps.append({"key":action})
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-avatar-groups", path, out / f"{name}.trace.json", *entry)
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
            assert a.size == b.size == (480*scale, 300*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        # The focused Next control paints last. IDs in this fixed template
        # preserve declaration order even when the focus ring is promoted.
        nodes = sorted(trees[i]["elements"],key=lambda node:node["id"])
        def by_role(role):
            return [n for n in nodes if n["role"] == role]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("focus",[n["label"] for n in nodes if n["focused"]],[n["name"] for n in state["ax"] if n["attrs"].get("focused")])
        for role,web_role in [("Group","group"),("Button","button"),("Image","image")]:
            check(role,[n["label"] for n in by_role(role)],[n["name"] for n in state["ax"] if n["role"]==web_role])
        button=by_role("Button")[-1]
        check("expanded",button["expanded"],False)
        item=nodes[nodes.index(by_role("Image")[0])-1]
        check("text", "".join(n["label"] or "" for n in nodes[nodes.index(button)+1:] if n["type"]=="span"),state["boxes"][-1]["text"])
        for node,box in zip([by_role("Group")[0],item,by_role("Image")[0],button],state["boxes"],strict=True):
            label=box["cls"]
            geometry(i,label,node["layoutBounds"],box)
            regions[label] = diff.crop(tuple(round(n*scale) for n in edges(box)))
            add_context_margin(regions, label, scale, edges(box))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


for job, steps in provider_pairs(jobs, Path("examples/avatar-groups/src/Counts.rv"), run):
    compare(job["id"], job["scale"], steps)
    for folder in (reference,out):
        with Image.open(folder/f"{job['id']}-0.png") as a, Image.open(folder/f"{job['id']}-12.png") as b:
            assert a.convert("RGB").tobytes()==b.convert("RGB").tobytes()
sys.exit(int(bool(report["issues"])))
