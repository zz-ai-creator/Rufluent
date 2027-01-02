"""Compare AvatarGroup on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_regions import add_context_box, context_bounds, frame_regions
from context_matrix import provider_pairs
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
local = sys.argv[4:] == ["--local-dir"]
direction = sys.argv[4:] == ["--direction"]
assert local or direction or len(sys.argv) == 4
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="avatar-groups-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = [step for step in json.loads(Path("examples/avatar-groups/test.json").read_bytes()) if "key" in step]
assert len(actions) == 5
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        if "probe" in web:
            print(f"{key} is a raster diagnostic. Use partial_raster.py for that comparison.", file=sys.stderr)
            sys.exit(2)
        assert web["version"] == "9.75.0" and len(web["states"]) == 6
        assert web["localDir"] == local and web.get("direction",False) == direction
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            if i:
                action = state["action"]
                expected = {"key":action}
                assert actions[i-1] == expected
                steps.append(expected)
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
    assert len(steps) == 23

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    # Compare the same group across actions as a separate diagnostic. A changed
    # browser raster never waives the direct native-versus-browser checks below.
    initial = references[key][0]["groups"]
    drift = []
    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (360*scale, 520*scale)
            web, native = a.convert("RGB"), b.convert("RGB")
            r,g,b = ImageChops.difference(web, native).split()
        if i == 0:
            first_web, first_native = web, native
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        snapshot = steps[4*i+1]
        assert snapshot["action"] == "tree"
        nodes = snapshot["elements"]
        assert [n["label"] for n in nodes if n["focused"]]==[a["name"] for a in state["ax"] if a["focused"]]
        assert [n["label"] for n in nodes if n["role"]=="Image"]==[a["name"] for a in state["ax"] if a["role"]=="image"]

        # The fixed fixture has no repeated templates. Positioned descendants
        # can paint after subsequent groups. Recover declaration order for
        # container membership, keeping the original AX order check above.
        assert len({n["template"] for n in nodes}) == len(nodes)
        nodes = sorted(nodes, key=lambda n: n["template"])
        groups = [j for j,node in enumerate(nodes) if node["role"]=="Group"]
        assert len(groups)==len(state["groups"])==7

        def region(name, box):
            add_context_box(regions, name, scale, edges(box))

        for j,group in enumerate(state["groups"]):
            root = groups[j]
            name = group["name"]
            assert nodes[root]["label"] == name
            geometry(i,name,nodes[root]["layoutBounds"],group["box"])
            region(name,group["box"])
            if i and group == initial[j]:
                box = context_bounds(web.size, scale, edges(group["box"]), 4)
                def change(first, current):
                    channels = ImageChops.difference(first.crop(box), current.crop(box)).split()
                    peak = ImageChops.lighter(ImageChops.lighter(*channels[:2]), channels[2])
                    return dict(over8=sum(peak.histogram()[9:]), peak=peak.getextrema()[1])
                browser = change(first_web, web)
                host = change(first_native, native)
                if browser["over8"] or host["over8"]:
                    drift.append(dict(index=i, action=state["action"], group=name,
                                      box=box, browser=browser, native=host))
            end = groups[j+1] if j+1<len(groups) else len(nodes)
            avatars = [k for k in range(root+1,end) if nodes[k]["role"]=="Image"]
            assert len(avatars)==len(group["items"])==3
            for k,item in zip(avatars,group["items"]):
                label = name+"/"+item["name"]
                assert nodes[k]["label"] == item["name"]
                assert nodes[k-1]["type"] == "div" and nodes[k-1]["role"] is None
                assert nodes[k-1]["id"] + 1 == nodes[k]["id"]
                # The initials follow the mask and palette in declaration order.
                mask, face, initials = nodes[k+1:k+4]
                assert mask["type"] == face["type"] == "div" and initials["type"] == "span"
                assert initials["label"] == item["initials"], (key, i, label, initials["label"], item["initials"])
                geometry(i,label+"/item",nodes[k-1]["layoutBounds"],item["box"])
                geometry(i,label,nodes[k]["layoutBounds"],item["avatar"])
                region(label,item["avatar"])
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out / f"{key}.drift.json").write_text(json.dumps(drift, indent=2))
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = "Local" if local else "Direction" if direction else "App"
source = Path("examples/avatar-groups/src") / f"{entry}.rv"
for job, steps in provider_pairs(jobs, source, run):
    compare(job["id"], job["scale"], steps)
    for directory in (out,reference):
        with Image.open(directory/f"{job['id']}-1.png") as first, Image.open(directory/f"{job['id']}-5.png") as last:
            assert first.convert("RGB").tobytes()==last.convert("RGB").tobytes()
sys.exit(int(bool(report["issues"])))
