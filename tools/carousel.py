"""Compare Carousel on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from context_regions import add_context_margin, frame_regions
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = sys.argv[4] if len(sys.argv)>4 else "--basic"
assert mode in ("--locked","--pointer","--autoplay","--images","--basic","--circular","--navigation")
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="carousel-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads((reference/"light-1.json").read_bytes())["states"]
actions = [state["action"] for state in actions]
assert len(actions)==(12 if mode=="--locked" else 10 if mode=="--pointer" else 8 if mode=="--autoplay" else 14 if mode in ("--navigation","--images") else 20)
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
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-carousel", path, out / f"{name}.trace.json", *entry)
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
            assert a.size == b.size == (440*scale,420*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        for role in ("Button","Region","Group","Tab","TabList","TabPanel"):
            native=sorted((n for n in nodes if n["role"]==role and not n.get("accessibilityHidden")), key=lambda n:n["label"] or "")
            web=sorted((n for n in state["ax"] if n["role"]==role.lower()),key=lambda n:n["name"])
            check(role+" names",[n["label"] for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Tab":
                check("selection",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
        viewport=next(b for b in state["boxes"] if b["cls"]=="fui-CarouselViewport")
        if mode=="--autoplay":
            trigger=next(n for n in nodes if n["role"]=="Button" and n["label"]=="Rotate")
            button=next(n for n in state["ax"] if n["name"]=="Rotate")
            check("pressed",trigger["ariaPressed"],button["attrs"]["pressed"]=="true")
        for index, box in enumerate(state["boxes"]):
            x,y,r,b=edges(box)
            if box["role"]=="tabpanel":
                x=max(x,viewport["x"])
                r=min(r,viewport["x"]+viewport["width"])
                if x>=r: continue
            name=str(index)+"-"+box["cls"]
            regions[name]=diff.crop(tuple(round(v*scale) for v in (x-3,y-3,r+3,b+3)))
            # A translated slider can be wholly outside the window while
            # a later card is visible. Keep its original crop and geometry.
            if (round((r+4)*scale) <= 0 or round((x-4)*scale) >= diff.width
                    or round((b+4)*scale) <= 0 or round((y-4)*scale) >= diff.height):
                report.setdefault("outsideViewport", []).append([key, i, name, x, y, r, b])
            else:
                add_context_margin(regions, name, scale, (x, y, r, b))
            if box["label"]:
                targets=[n for n in nodes if n["label"]==box["label"] and n["role"] is not None]
            else:
                # The viewport and icons immediately follow their owner in template order.
                anchors={}
                if box["cls"]=="fui-CarouselViewport": anchors[index]=(index+1,-1)
                if box["cls"]=="fui-CarouselNavContainer": anchors[index]=(index+1,-1)
                owner, offset=anchors.get(index,(index-1,1))
                label=state["boxes"][owner]["label"]
                ids=[n["template"] + offset for n in nodes if n["label"]==label and n["role"]]
                targets=[n for n in nodes if n["template"] in ids]
            check(name+" count",len(targets),1)
            if targets: geometry(i,name,targets[0]["bounds"],box)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = {"--circular": "Circular", "--images": "Images", "--autoplay": "Autoplay",
         "--locked": "Locked"}.get(mode, "App")
source = Path("examples/carousel/src") / f"{entry}.rv"
assets = ("morning.svg", "noon.svg", "evening.svg") if mode == "--images" else ()
for theme in ("light", "dark"):
    fixture = themed_source(source, theme, assets)
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    for job, steps in zip(group, run(group,theme+"-matrix",fixture), strict=True):
        compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
