"""Compare TagPicker on the Rust renderer with frozen Chromium states."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from context_matrix import themed_source
from gallery_regions import collect
from visual_matrix import VisualMatrix, digest

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("cli")
parser.add_argument("renderer")
parser.add_argument("reference")
parser.add_argument("--provider", choices=("light", "dark"),
                    help="Match an explicit Fluent theme in the reference's light document")
parser.add_argument("--recheck", type=Path, help="Verify a saved matrix offline")
parser.add_argument("--include", nargs=2, action="append", default=[], metavar=("SCENARIO", "REFERENCE"),
                    help="Add a distinct App.rv scenario to this host (tags, editing, pointer, caret, press)")
modes = parser.add_mutually_exclusive_group()
for flag in ("tags", "locked", "editing", "pointer", "button", "caret", "press"):
    modes.add_argument("--" + flag, dest="scenario", action="store_const", const=flag)
args = parser.parse_args()
scenario = args.scenario or "tags"
suites = {scenario: Path(args.reference)}
for extra, directory in args.include:
    if scenario in ("button", "locked") or extra not in ("tags", "editing", "pointer", "caret", "press"):
        parser.error("--include requires scenarios sharing App.rv")
    if extra in suites:
        parser.error(f"Duplicate scenario: {extra}")
    suites[extra] = Path(directory)
source = {"locked": "examples/tag-picker/src/Locked.rv", "button": "examples/tag-picker/src/Button.rv"}.get(scenario)
if args.provider:
    source = themed_source(Path(source or "examples/tag-picker/src/App.rv"), args.provider)
argv = [args.cli, args.renderer, args.reference]
if args.recheck:
    argv.extend(["--recheck", str(args.recheck)])
matrix = VisualMatrix("tag-picker", argv, prefix="tag-picker-" + scenario)
out, report = matrix.root, matrix.report
report["reference"] = {}
report["scenario"] = list(suites) if args.include else scenario
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


def prepare(scenario, reference):
    mode = "--" + scenario
    states = json.loads((reference / "light-1.json").read_bytes())["states"]
    actions = [state["action"] for state in states]
    assert len(actions) == {"tags": 22, "locked": 9, "editing": 9, "pointer": 11, "button": 12, "caret": 15, "press": 10}[scenario]
    for theme in ([args.provider] if args.provider else ("light", "dark")):
        for scale in (1, 2):
            profile = f"{theme}-{scale}"
            key = f"{scenario}-{profile}" if args.include else profile
            record = (reference / f"{profile}.json").read_bytes()
            report["reference"][key] = hashlib.sha256(record).hexdigest()
            web = json.loads(record)
            assert web.get("scenario","--tags")==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
            assert [s["action"] for s in web["states"]] == actions
            references[key] = (scenario, reference, profile, web["states"])
            steps = []
            for i, state in enumerate(web["states"]):
                action = actions[i]
                if isinstance(action,list): steps.append({"pointerMove":action})
                elif action in ("down", "up"):
                    point = actions[i-1] if action == "down" else actions[i-2]
                    assert isinstance(point, list) and (action == "down" or actions[i-1] == "down")
                    steps.append({"pointerDown" if action == "down" else "pointerUp": point})
                elif action=="pick":
                    steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
                elif isinstance(action,str) and action.startswith("text:"):
                    # The browser uses keyboard.type. The focused control decides whether to insert.
                    focus = [n["role"] for n in web["states"][i-1]["ax"] if n["attrs"].get("focused")]
                    assert focus in (["option"], ["combobox"])
                    for char in action[5:]:
                        steps.append({"key": char})
                elif i: steps.append({"key":action})
                steps.append({"advanceMs": 32})
                steps.append({"tree": True})
                steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
            matrix.add(key, "light" if args.provider else theme, scale, steps, "reduce")


def compare(key, scale, steps):
    scenario, reference, profile, states = references[key]
    mode = "--" + scenario
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    trees = [step for step in steps if step["action"]=="tree"]
    assert len(trees) == len(states)

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(states):
        shot = f"{profile}-{i}.png"
        native_shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/native_shot) as b:
            assert a.size == b.size == (480*scale,520*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        zones = matrix.regions(reference / shot, scale, reference / f"{profile}.json", f"/states/{i}/hashes")
        recorded, skipped = collect(state, *diff.size, scale)
        assert recorded and not (skipped.keys() - {"empty"}), (key, i, skipped)
        report.setdefault("emptyRegions", {})[native_shot] = skipped["empty"]
        zones.extend(recorded)
        matrix.pairs[-1]["native"] = str(out / native_shot)
        matrix.pairs[-1]["id"] = f"{matrix.package}/{scenario}/{shot}"
        regions = {"viewport": diff}
        if scenario == "press":
            control, = [box for box in state["boxes"] if box["cls"] == "fui-TagPickerControl"]
            x, y, right, bottom = edges(control)
            # Isolate straight strokes from antialiasing at the four rounded corners.
            for edge, box in (("side", [x, y+4, 1, bottom-y-8]),
                              ("bottom", [x+4, bottom-1, right-x-8, 1])):
                zones.append(dict(name=edge, box=box))
                l, t, width, height = box
                regions[edge] = diff.crop(tuple(round(v*scale) for v in (l, t, l+width, t+height)))
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def by_role(*roles):
            # Focus outlines can promote the painted row. Restore vertical order.
            return sorted([n for n in nodes if n["role"] in roles],key=lambda n: n["layoutBounds"]["y"])
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        trigger = "ComboBox" if mode=="--button" else "EditableComboBox"
        for role in ("Button",trigger,"ListBox","Option","Group"):
            native=by_role(role)
            web=[n for n in state["ax"] if n["role"]==role.removeprefix("Editable").lower()]
            if role in ("Option","ListBox","Button"):
                native.sort(key=lambda n:n["label"] or "")
                web.sort(key=lambda n:n["name"])
            if role=="Button":
                native.sort(key=lambda n:n["label"])
                web.sort(key=lambda n:n["name"])
                check("toggle expanded",[n["expanded"] for n in native],[n["attrs"].get("expanded") for n in web])
            check(role+" names",[n["label"] or "" for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Option":
                check("raw selected",[n["selected"] for n in native],[None if n["type"]=="button" else False for n in native])
                check("selected",[n["accessibleSelected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role==trigger:
                check("value",[n["value"] for n in native],[web[0].get("value","")])
                check("expanded",[n["expanded"] for n in native],[n["attrs"]["expanded"] for n in web])
                check("controls",[bool(n["controls"]) for n in native],[bool(n["attrs"].get("controls")) for n in web])
        combos = by_role(trigger)
        for combo in combos if mode!="--button" else []:
            sel=combo["selection"]
            start,end=state["selection"]
            check("selection",[sel["text"],sel["caret"],sel["composing"]],[state["value"][start:end],end,False])
            check("autocomplete",combo["ariaAutoComplete"],None)
        options = by_role("Option")
        check("active descendant",[n["activeDescendant"] for n in combos],
              [n["controls"]+"-"+label if label and n["controls"] else label for n,label in zip(combos,state["desc"])])
        popup = [n for n in by_role("ListBox") if not n["label"]]
        group = [n for n in by_role("ListBox") if n["label"]]
        tags = sorted((n for n in options if n["type"]=="button"),key=lambda n:n["layoutBounds"]["x"])
        rows = [n for n in options if n not in tags]
        expanded = any(n["attrs"]["expanded"] for n in state["ax"] if n["role"]=="combobox")
        check("popup count",len(popup),int(expanded))
        if popup:
            check("controls target",combos[0]["controls"],popup[0]["elementId"])
        # Generic is a structural role. A keyboard entry is not the field
        # owning the popup. Account for both, including hidden nodes.
        generic = by_role("Generic")
        entry_id = combos[0]["elementId"] + "-tags"
        entries = [n for n in generic if n["elementId"] == entry_id]
        shells = [n for n in generic if n["elementId"] != entry_id]
        if entries:
            check("tag entry count", len(entries), int(bool(tags)))
            for entry in entries:
                check("tag entry semantics",
                      [entry["type"], entry["accessibilityHidden"], entry["focused"],
                       entry["label"], entry["ariaOwns"]],
                      ["div", True, False, "", None])
                check("tag entry layout", entry["layoutBounds"],
                      {"x": 0, "y": 0, "width": 1, "height": 1})
        check("control exposed", [n["accessibilityHidden"] for n in shells], [False])
        check("owns", [n["ariaOwns"] for n in shells], [combos[0]["controls"]])
        for cls,children in [("fui-TagPickerControl",shells),("fui-TagPickerButton" if mode=="--button" else "fui-TagPickerInput",combos),
                             ("fui-TagPickerGroup",group),("fui-Tag",tags),("fui-Listbox",popup),
                             ("fui-TagPickerOptionGroup",by_role("Group")),("fui-Option",rows)]:
            boxes=[b for b in state["boxes"] if b["cls"]==cls]
            if not expanded and cls in ("fui-Listbox","fui-TagPickerOptionGroup","fui-Option"):
                check("collapsed "+cls,[(b["width"],b["height"]) for b in boxes],[(0,0)]*len(boxes))
                check("hidden "+cls,len(children),0)
                continue
            check(cls,len(children),len(boxes))
            for j,(node,box) in enumerate(zip(children,boxes)):
                label=f"{j}-{cls}"
                geometry(i,label,node["layoutBounds"],box)
                x,y,r,b=edges(box)
                regions[label] = diff.crop(tuple(round(n*scale) for n in (x-3,y-3,r+3,b+3)))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


for name, directory in suites.items():
    prepare(name, directory)
if args.recheck:
    original = json.loads((out / "report.json").read_bytes())
    assert original["reference"] == report["reference"], "Browser reference changed"
    assert original["scenario"] == report["scenario"], "Scenario changed"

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
