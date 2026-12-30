"""Compare the table resize handle on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from context_regions import add_context_margin, frame_regions

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = "--resize"
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="table-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start","Tab","Enter","ArrowRight","Shift+ArrowLeft","Escape","Enter","ArrowLeft","Space","Tab","Shift+Tab",[195,84],"down","up",[204,84],[195,84],"down",[230,84],[260,84],"up",[430,300],[260,84],"down",[50,84],"up",[10,300]]
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list): steps.append({"pointerMove":action})
            elif action in ("down","up"):
                pos = next(a for a in reversed(actions[:i]) if isinstance(a,list))
                steps.append({"pointerDown" if action=="down" else "pointerUp":pos})
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 300})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = subprocess.run([cli, "test", "-p", "rufluent-tables", *entry, "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", path, "--json"], capture_output=True)
    (out / f"{name}.trace.json").write_bytes(proc.stdout)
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
            assert a.size == b.size == (440*scale,420*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        header = next(b for b in state["boxes"] if b["cls"] == "fui-TableHeaderCell")
        probes = []
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("status", [n["label"] for n in nodes if (n["label"] or "").startswith("Width ")], [state["status"]])
        ordered = sorted(nodes, key=lambda n: n["template"] or 0)
        ax = state["ax"]
        for role in ("button","table","columnheader","separator"):
            check(role,[n["label"] for n in ordered if (n["role"] or "").lower()==role and not n["accessibilityHidden"]],
                  [n["name"] for n in ax if n["role"]==role])
        check("focus", [(n["role"].lower(),n["label"]) for n in nodes if n["focused"]],
              [(n["role"],n["name"]) for n in ax if n["attrs"].get("focused")])
        boxes = [n for n in ordered if n["role"] in ("Table","ColumnHeader","Separator","Cell")]
        for j,(node,box) in enumerate(zip(boxes,state["boxes"],strict=True)):
            tag = f"{j}-{box['cls']}"
            geometry(i,tag,node["layoutBounds"],box)
            x,y,r,b = edges(box)
            regions[tag] = diff.crop(tuple(round(v*scale) for v in (x-2,y-2,r+2,b+2)))
            add_context_margin(regions, tag, scale, (x, y, r, b))
            if node["role"] == "ColumnHeader":
                probes.append((x + 6, y + 5))
            if node["role"] == "Separator":
                check("hidden",node["accessibilityHidden"],box["hidden"]=="true")
                check("orientation",node["orientation"],"horizontal")
                if box["hidden"]=="false":
                    check("value text",node["value"] or "",next(e["attrs"]["valuetext"] for e in ax if e["role"]=="separator"))
                probes.append(((x + r) / 2, (y + b) / 2))
                if box["hidden"] == "false":
                    # The keyboard focus outline belongs to the column, including unsortable headers.
                    hx, hy, hr, hb = edges(header)
                    probes.extend([((hx + hr) / 2, hy - 1), (hx - 1, (hy + hb) / 2)])
                center = diff.getpixel((round((x+8)*scale),round((y+16)*scale)))
                frame["center"] = center
                if center>8: report["issues"].append([key,i,"line",center])
        samples = [diff.getpixel((int(x * scale), int(y * scale))) for x, y in probes]
        frame["flat"] = samples
        if max(samples) > 1:
            report["issues"].append([key, i, "flat", samples])
        frame["exact"] = {}
        for name, region in regions.items():
            frame["exact"][name] = sum(region.histogram()[1:])
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = ["examples/tables/src/Resize.rv"]
for job, steps in zip(jobs, run(jobs,"matrix",*entry), strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
