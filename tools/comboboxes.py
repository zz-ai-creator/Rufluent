"""Compare Combobox on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import argparse
import sys
from gallery_regions import collect
from visual_matrix import VisualMatrix

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

ACTIONS = {
    "default": [
        "start", "Tab", "Tab", "ArrowDown", "ArrowDown", "Enter", "Control+a",
        "text:b", "text:l", "ArrowDown", "Enter", "ArrowDown", "End", "Enter",
        "Escape", "Tab", "Shift+Tab", "Control+a", "text:am", "Enter", [110, 88],
        "pick", [90, 160], "pick", [76, 40], "pick",
    ],
    "editing": [
        "start", "Tab", "Tab", "Enter", "ArrowDown", "Space", "Control+a",
        "text:q", "Escape", "Enter", "End", "Enter", "Control+a", "Backspace",
        "text:d", "ArrowLeft", "ArrowRight", "ArrowDown", "Space", "Control+a", "text:am",
        "ArrowLeft", "Escape", "Tab", "Shift+Tab", "Control+a", "text:Blue", "Tab",
        "Shift+Tab", "ArrowDown", "Home", "Escape",
    ],
    "freeform": [
        "start", "Tab", "Tab", "text:x", "Escape", "Tab", "Tab",
        "Shift+Tab", "Shift+Tab", "ArrowDown", "Enter", "Control+a", "text:b", "Enter",
        "Control+a", "text:q", "Escape", "Control+a", "text:c", "Enter", "Escape",
        "Control+a", "text:d", "Escape",
        [253, 88], "pick", [5, 5], "Escape",
        [98, 88], "pick", [5, 5], "Escape",
        "Control+a", "text:z", [253, 88], "pick", [253, 88], "pick", [5, 5],
        "Tab", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Space",
        "Tab", "Control+a", "text:d", "Escape",
        [253, 88], "pick", [5, 5], "Escape",
        [98, 88], "pick", [5, 5], "Escape",
        "Control+a", "text:y", "Escape", "ArrowDown", "Enter",
        "Control+a", "Backspace", "Tab", "Tab",
    ],
}
ENTRIES = {"default": None, "editing": None, "freeform": "examples/comboboxes/src/Freeform.rv"}
PREFIXES = {"default": "comboboxes", "editing": "combo-edits", "freeform": "combo-free"}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


def prepare(matrix, name, reference, grouped):
    out, report = matrix.root, matrix.report
    references = {}
    actions = ACTIONS[name]
    for theme in ("light", "dark"):
        for scale in (1, 2):
            profile = f"{theme}-{scale}"
            key = f"{name}-{profile}" if grouped else profile
            record = (reference / f"{profile}.json").read_bytes()
            report["reference"][key] = hashlib.sha256(record).hexdigest()
            web = json.loads(record)
            assert web["version"] == "9.75.0" and len(web["states"]) == len(actions)
            assert [s["action"] for s in web["states"]] == actions
            references[key] = (name, reference, profile, web["states"])
            steps = []
            for i, state in enumerate(web["states"]):
                action = actions[i]
                if isinstance(action,list): steps.append({"pointerMove":action})
                elif action=="pick":
                    steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
                elif isinstance(action,str) and action.startswith("text:"):
                    # The React reference calls keyboard.type, including the printable key edges.
                    for char in action[5:]: steps.append({"key":char})
                elif i: steps.append({"key":action})
                steps.append({"advanceMs": 32})
                steps.append({"tree": True})
                steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
            matrix.add(key, theme, scale, steps, "reduce")
    return references


def compare(matrix, key, scale, steps, expected):
    out, report = matrix.root, matrix.report
    scenario_name, reference, profile, states = expected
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
        matrix.pairs[-1]["id"] = f"{matrix.package}/{scenario_name}/{shot}"
        regions = {"viewport": diff}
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
        for role in ("Button","EditableComboBox","ListBox","Option"):
            native=by_role(role)
            web=[n for n in state["ax"] if n["role"]==role.removeprefix("Editable").lower()]
            if role=="Button":
                native.sort(key=lambda n:n["label"])
                web.sort(key=lambda n:n["name"])
                check("toggle expanded",[n["expanded"] for n in native],[n["attrs"].get("expanded") for n in web])
            check(role+" names",[n["label"] or "" for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Option":
                check("selected",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role=="EditableComboBox":
                check("value",[n["value"] for n in native],[state["value"]])
                check("expanded",[n["expanded"] for n in native],[n["attrs"]["expanded"] for n in web])
                check("controls",[bool(n["controls"]) for n in native],[bool(n["attrs"].get("controls")) for n in web])
        combos = by_role("EditableComboBox")
        for combo in combos:
            sel=combo["selection"]
            start,end=state["selection"]
            check("selection",[sel["text"],sel["caret"],sel["composing"]],[state["value"][start:end],end,False])
            check("autocomplete",combo["ariaAutoComplete"],None)
        options = by_role("Option")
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
        icons = [n for n in by_role("Button") if n["label"]=="Open Colors"]
        for cls,children in [("fui-Combobox",shells),("fui-Combobox__input",combos),
                             ("fui-Combobox__expandIcon",icons),("fui-Listbox",by_role("ListBox")),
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


def run(args, suites, saved):
    name = next(iter(suites))
    argv = [args.cli, args.renderer, str(suites[name])]
    if saved is not None:
        argv.extend(["--recheck", str(saved)])
    matrix = VisualMatrix("comboboxes", argv, prefix=PREFIXES[name])
    matrix.report["reference"] = {}
    references = {}
    for scenario, directory in suites.items():
        references.update(prepare(matrix, scenario, directory, len(suites) > 1))
    if saved is not None:
        original = json.loads((matrix.root / "report.json").read_bytes())
        assert original["reference"] == matrix.report["reference"], "Browser reference changed"
    results = matrix.run(source=ENTRIES[name])
    for job in matrix.jobs:
        data = results[job["id"]]
        assert data["behavior"] == "rust" and not data["requiresVm"]
        plan = json.loads(Path(job["scenario"]).read_bytes())
        for command, step in zip(plan, data["steps"], strict=True):
            assert step["ok"] and list(command) == [step["action"]]
        compare(matrix, job["id"], job["scale"], data["steps"], references[job["id"]])
    matrix.finish()
    return matrix


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli")
    parser.add_argument("renderer")
    parser.add_argument("reference", type=Path)
    parser.add_argument("--recheck", type=Path, action="append", default=[],
                        help="One saved directory per host, or per separately recorded scenario")
    parser.add_argument("--include", nargs=2, action="append", default=[], metavar=("SCENARIO", "REFERENCE"),
                        help="Add default, editing or freeform to this batch")
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--editing", dest="scenario", action="store_const", const="editing")
    variants.add_argument("--freeform", dest="scenario", action="store_const", const="freeform")
    args = parser.parse_args()
    suites = {args.scenario or "default": args.reference}
    for name, path in args.include:
        if name not in ENTRIES or name in suites:
            parser.error(f"Unknown or duplicate scenario {name!r}")
        suites[name] = Path(path)

    # Preserve the original host boundaries when reviewing older single-scenario runs.
    if len(args.recheck) == len(suites):
        groups = [{name: path} for name, path in suites.items()]
    else:
        hosts = {}
        for name, path in suites.items():
            hosts.setdefault(ENTRIES[name], {})[name] = path
        groups = list(hosts.values())
    if args.recheck and len(args.recheck) != len(groups):
        parser.error("Supply one --recheck per host or per separately saved scenario")
    failed = False
    for group, saved in zip(groups, args.recheck or [None] * len(groups), strict=True):
        matrix = run(args, group, saved)
        failed |= bool(matrix.report["issues"])
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
