"""Compare Dropdown on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import argparse
import sys
from gallery_regions import collect
from gallery_pixels import regions as expanded_regions
from visual_matrix import VisualMatrix, digest

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("cli")
parser.add_argument("renderer")
parser.add_argument("reference")
parser.add_argument("--recheck", type=Path, help="Verify an existing native capture offline")
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--styles", action="store_true")
mode.add_argument("--controlled", action="store_true")
mode.add_argument("--selection", action="store_true")
args = parser.parse_args()
styles, controlled = args.styles, args.controlled
source = None
if styles or controlled or args.selection:
    source = Path("examples/dropdowns/src") / (
        "Styles.rv" if styles else "Controlled.rv" if controlled else "Selection.rv"
    )
prefix = "dropdowns"
argv = [args.cli, args.renderer, args.reference]
if args.recheck:
    argv.extend(["--recheck", str(args.recheck)])
matrix = VisualMatrix("dropdowns", argv, prefix=prefix)
scenario_name = source.stem.lower() if source else "default"
out, reference, report = matrix.root, matrix.args.reference, matrix.report
report["reference"] = {key: digest(reference / f"{key}.json")
                       for key in ("light-1", "light-2", "dark-1", "dark-2")}
if args.recheck:
    original = json.loads((out / "report.json").read_bytes())
    assert original["reference"] == report["reference"], "Browser reference changed"
actions = ["start","Tab","Tab","Enter","ArrowDown","ArrowDown","Enter","ArrowDown","Enter","Space","Home","Escape","ArrowUp","Home","Space","Tab","Shift+Tab",[110,88],"pick",[98,160],"pick",[110,88],"pick",[76,40],"pick"]
if styles: actions = ["start"] + ["Tab"]*12 + ["Shift+Tab"]
if args.selection:
    actions = [
        "start", "Tab", "Tab", "Enter", "Enter", "ArrowDown", "ArrowDown", "Enter",
        "ArrowDown", "End", "Enter", "Tab", "Enter", "Shift+Tab", "Enter", "Escape",
        "Space", "Home", "Enter", [110, 88], "pick", [98, 160], "pick", "Tab", "Enter",
    ]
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
            elif action=="pick":
                steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        matrix.add(key, theme, scale, steps, "reduce")


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(actions)

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        error = max(error, abs(actual["width"] - expected["width"]),
                    abs(actual["height"] - expected["height"]))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == ((572*scale,420*scale) if styles else (480*scale,520*scale))
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        zones = matrix.regions(reference / shot, scale, reference / f"{key}.json", f"/states/{i}/hashes")
        recorded, skipped = collect(state, *diff.size, scale)
        assert recorded and not (skipped.keys() - {"empty"}), (key, i, skipped)
        report.setdefault("emptyRegions", {})[shot] = skipped["empty"]
        if not styles:
            root, = [b for b in state["boxes"] if b["cls"] == "fui-Dropdown"]
            outline, = [r for r in recorded if r["box"] == [root[k] for k in ("x", "y", "width", "height")]]
            outline["probes"] = [[root["x"] + root["width"]/2, root["y"]],
                                 [root["x"], root["y"] + root["height"]/2]]
        zones.extend(recorded)
        scores = expanded_regions(dict(regions=zones, scale=scale), diff)
        metrics.setdefault("expanded", []).append(scores)
        for zone in scores:
            if zone["flagged"]:
                report["issues"].append([key, i, zone["name"], "expanded", zone["over8"], zone["flatPeak"]])
        matrix.pairs[-1]["id"] = f"{matrix.package}/{scenario_name}/{shot}"
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def by_role(*roles):
            # Focus outlines can promote the painted row. Use the vertical order
            # within each column. Underlined buttons have no side borders.
            return sorted([n for n in nodes if n["role"] in roles],key=lambda n: (n["layoutBounds"]["x"] >= 572/2, n["layoutBounds"]["y"]) if styles else n["layoutBounds"]["y"])
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        if not styles: check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        for role in ("Button","ComboBox","ListBox","Option"):
            native=by_role(role)
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            check(role+" names",[n["label"] or "" for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Option":
                check("selected",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role=="ComboBox":
                check("value",[n["value"] for n in native],[n["value"] for n in web])
                check("expanded",[n["expanded"] for n in native],[n["attrs"]["expanded"] for n in web])
                check("controls",[bool(n["controls"]) for n in native],[bool(n["attrs"].get("controls")) for n in web])
        combos = by_role("ComboBox")
        options = by_role("Option")
        check("caption", [nodes[nodes.index(n)+1]["label"] for n in combos],
              [b["text"] for b in state["boxes"] if b["cls"] == "fui-Dropdown__button"])
        check("active descendant",[n["activeDescendant"] for n in combos],
              [n["controls"]+"-"+label[0] if label and n["controls"] else label for n,label in zip(combos,state["desc"])])
        # When the trigger stays focused, React retains a hidden subtree.
        # Require no exposed options and no painted area in the closed state.
        expanded = any(n["attrs"]["expanded"] for n in state["ax"] if n["role"]=="combobox")
        if not expanded:
            check("closed popup",len(by_role("ListBox","Option")),0)
            check("closed references",[(n["controls"], n["activeDescendant"]) for n in combos],[(None,None)]*len(combos))
        marks = [nodes[nodes.index(n)+1] for n in options]
        shells = [nodes[nodes.index(n)-1] for n in combos]
        icons = [nodes[nodes.index(n)+2] for n in combos]
        for cls,children in [("fui-Dropdown",shells),("fui-Dropdown__button",combos),
                             ("fui-Dropdown__expandIcon",icons),("fui-Listbox",by_role("ListBox")),
                             ("fui-Option",options),("fui-Option__checkIcon",marks)]:
            boxes=[b for b in state["boxes"] if b["cls"]==cls]
            if not expanded and cls in ("fui-Listbox","fui-Option","fui-Option__checkIcon"):
                check("collapsed "+cls,[(b["width"],b["height"]) for b in boxes],[(0,0)]*len(boxes))
                check("hidden "+cls,len(children),0)
                continue
            check(cls,len(children),len(boxes))
            for j,(node,box) in enumerate(zip(children,boxes)):
                label=f"{j}-{cls}"
                geometry(i,label,node["layoutBounds"],box)
                regions[label] = diff.crop(tuple(round(n*scale) for n in edges(box)))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


results = matrix.run(source=source)
for job in matrix.jobs:
    data = results[job["id"]]
    assert data["behavior"] == "rust" and not data["requiresVm"]
    plan = json.loads(Path(job["scenario"]).read_bytes())
    for command, step in zip(plan, data["steps"], strict=True):
        assert step["ok"] and list(command) == [step["action"]]
    compare(job["id"], job["scale"], data["steps"])
matrix.finish()
sys.exit(int(bool(report["issues"])))
