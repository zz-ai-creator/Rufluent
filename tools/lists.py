"""Compare List on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from context_matrix import themed_source
from ruvis_pin import run_matrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
controlled = sys.argv[4:] == ["--controlled"]
switching = sys.argv[4:] == ["--switching"]
assert controlled or switching or not sys.argv[4:]
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="lists-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start", "Tab", "Tab", "ArrowDown", "Enter", "End", "Space", "Home", "ArrowUp", "Tab", "ArrowDown", "Space", "ArrowDown", "Enter", "Home", "Space", "Tab", "Shift+Tab", "Shift+Tab", [100, 167], "pick", [100, 260], "pick", [100, 235], "pick", [36, 211], "pick"]
if controlled: actions = ["start", "Tab", "Tab", "ArrowDown", "Enter", "Space", "ArrowDown", "Space", "Enter", "Tab", "Shift+Tab", [100, 105], "pick", [36, 83], "pick"]
if switching: actions = ["start","Tab","Enter","Tab","Shift+Tab","Space","Tab","ArrowDown","Space","ArrowDown","Enter"]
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
            elif action=="pick":
                steps.extend([{k:actions[i-1]} for k in ("pointerDown","pointerUp")])
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-lists", path, out / f"{name}.trace.json", *entry)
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
            assert a.size == b.size == (480*scale, 440*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def by_role(*roles):
            # Focus outlines can promote the painted row. Use the vertical order
            # for this single column fixture, never a label as the row key.
            return sorted([n for n in nodes if n["role"] in roles],key=lambda n:n["layoutBounds"]["y"])
        def check(name,actual,expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("History ")],[state["history"]])
        for role in ("Button","List","ListItem","ListBox","Option","Checkbox"):
            native=by_role(role)
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            check(role+" names",[n["label"] or "" for n in native],[n["name"] for n in web])
            for flag in ("focused","disabled"):
                check(role+" "+flag,[n[flag] for n in native],[n["attrs"].get(flag,False) for n in web])
            if role=="Option":
                check("selected",[n["selected"] for n in native],[n["attrs"]["selected"] for n in web])
            if role=="Checkbox":
                check("checked",[n["checked"] for n in native],[n["attrs"]["checked"]=="true" for n in web])
            if role=="List":
                check("plain list multi",[n["ariaMultiselectable"] for n in native],[None]*len(web))
            if role=="ListBox":
                # The single-selection fixture omits the DOM attribute. Chrome
                # exposes its effective default as false on the AX listbox.
                values = [n["ariaMultiselectable"] for n in native]
                check("multi attribute",values,([] if switching and 2 <= i <= 4 else [None if controlled else True]))
                check("multi",[v is True for v in values],[n["attrs"]["multiselectable"] for n in web])
        controls=by_role("Checkbox")
        # RCheckbox declares span, input, indicator in template order.
        # The positioned input can paint after the indicator and its glyph.
        def part(control, offset, tag):
            node, = (n for n in nodes if n["template"] == control["template"] + offset and n["type"] == tag)
            return node
        holders=[part(n,-1,"span") for n in controls]
        indicators=[part(n,1,"div") for n in controls]
        for cls,children in [("fui-List",by_role("List","ListBox")),("fui-ListItem",by_role("ListItem","Option")),
                             ("fui-Checkbox",holders),("fui-Checkbox__indicator",indicators)]:
            boxes=[b for b in state["boxes"] if b["cls"]==cls]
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
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


source = Path("examples/lists/src") / ("Switching.rv" if switching else "Controlled.rv" if controlled else "App.rv")
captures = []
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    captures.extend(run(group, theme+"-matrix", themed_source(source, theme)))
for job, steps in zip(jobs, captures, strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
