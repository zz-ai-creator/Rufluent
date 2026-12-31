"""Compare AvatarGroupPopover on the Rust renderer with frozen Chromium states."""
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

assert len(sys.argv) in (4,5)
cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="avatar-overflow-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
mode = sys.argv[4] if len(sys.argv)==5 else "overflow"
assert mode in ("overflow","initial","controlled","reverse")
actions = ["start","Tab","Tab","Enter","Tab","Shift+Tab","Escape","Space","outside","trigger","inside","before","after"]
if mode == "initial":
    actions = ["start","Tab","Shift+Tab","Escape","Tab"]
elif mode == "reverse":
    actions = ["start","Tab","Shift+Tab","Escape","Shift+Tab"]
elif mode == "controlled":
    actions = ["start","Tab","Tab","Enter","Enter","Tab","Escape","Escape","Tab"]
points = {"outside":[440,420], "trigger":[124,88], "inside":[55,135], "before":[55,40], "after":[55,135]}
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert web.get("mode","overflow") == mode
        assert not web.get("behavior") or mode != "overflow"
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = state["action"]
            if action in points:
                for kind in ("pointerMove","pointerDown","pointerUp"):
                    steps.append({kind: points[action]})
            elif i:
                steps.append({"key":action})
            steps.append({"advanceMs": 500})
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
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        opened = state["expanded"] == "true"
        def by_role(role):
            return [n for n in nodes if n["role"] == role]
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("focus",[(n["role"].lower(),n["label"]) for n in nodes if n["focused"] and n["role"]],
              [(n["role"],n["name"]) for n in state["ax"] if n["role"]!="RootWebArea" and n["attrs"].get("focused")])
        check("hits",[n["label"] for n in nodes if (n["label"] or "").startswith("Hits " if mode=="overflow" else "Log ")],[state["hits"]])
        check("dialog",[(n["label"],n["ariaModal"]) for n in by_role("Dialog")],
              [(n["name"],n["attrs"]["modal"]) for n in state["ax"] if n["role"]=="dialog"])
        check("tooltip",[n["label"] for n in by_role("Tooltip")],[a["name"] for a in state["ax"] if a["role"]=="tooltip"])
        check("list",len(by_role("List")),sum(n["role"]=="list" for n in state["ax"]))
        check("members",len(by_role("ListItem")),sum(n["role"]=="listitem" for n in state["ax"]))
        buttons = [n for n in by_role("Button") if n["label"]=="View more people."]
        check("expanded",[n["expanded"] for n in buttons],[opened])
        avatars = [k for k,n in enumerate(nodes) if n["role"]=="Image"]
        check("order",[nodes[k]["label"] for k in avatars],[b["name"] for b in state["boxes"] if b["cls"]=="fui-Avatar"])
        if mode != "overflow":
            # A detached surface can pass the focus checks while losing its anchor.
            surfaces = [b for b in state["boxes"] if b["cls"] == "fui-PopoverSurface"]
            assert len(surfaces) == int(opened)
            dialogs = by_role("Dialog")
            check("surface count", len(dialogs), len(surfaces))
            for dialog, box in zip(dialogs, surfaces):
                geometry(i, "surface", dialog["layoutBounds"], box)
            continue
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (480*scale, 520*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        # In this fixed fixture each GroupItem div immediately precedes
        # its Avatar in the template. Positioned images may paint much later.
        # Keep the original image order and never pair by visual proximity.
        items = []
        for k in avatars:
            avatar = nodes[k]
            item, = [n for n in nodes if n["template"] == avatar["template"] - 1]
            assert item["type"] == "div" and item["role"] is None
            assert item["id"] + 1 == avatar["id"]
            items.append(item)
        mapping = {"fui-AvatarGroup":by_role("Group"),"fui-AvatarGroupPopover__triggerButton":buttons,
                   "fui-PopoverSurface":by_role("Dialog"),"fui-AvatarGroupPopover__content":by_role("List"),
                   "fui-AvatarGroupItem":items, "fui-Avatar":[nodes[k] for k in avatars]}
        for j,box in enumerate(state["boxes"]):
            cls = box["cls"]
            if cls not in mapping:
                continue
            label = f"{j}-{cls}"
            if not mapping[cls]:
                report["issues"].append([key,i,label,"missing"])
                continue
            geometry(i,label,mapping[cls].pop(0)["layoutBounds"],box)
            regions[label] = diff.crop(tuple(round(n*scale) for n in edges(box)))
            add_context_margin(regions, label, scale, edges(box))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


entry = "Initial" if mode == "reverse" else mode.title()
for job, steps in provider_pairs(jobs, Path(f"examples/avatar-groups/src/{entry}.rv"), run):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
