"""Compare standalone and inline Toast on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

import ruvis_pin
from context_matrix import themed_source

cli, renderer, reference = map(Path, sys.argv[1:4])
live=sys.argv[4:] in (["--live"], ["--live-visual"])
assert live or len(sys.argv)==4
out = Path(tempfile.mkdtemp(dir="target/rust",prefix="toaster-" if live else "toast-")).resolve()
print(out,flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start","Tab","Enter","Tab","Space","Tab","Enter","Tab","Shift+Tab"]
if live:
    actions=["start","Tab","Enter","Tab","Enter","Tab","Tab","Enter","Tab","Delete","Shift+Tab","Enter","Tab","Escape"]
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web.get("live",False)==live and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
        assert [s["action"] for s in web["states"]] == actions
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            action = actions[i]
            if isinstance(action,list): steps.append({"pointerMove":action})
            elif action in ("down","up"):
                pos = actions[i-1 if action=="down" else i-2]
                steps.append({"pointerDown" if action=="down" else "pointerUp":pos})
            elif i: steps.append({"key":action})
            steps.append({"advanceMs": 32})
            if live:
                # Web waits 120 ms, awaits finite animations, then awaits 2 rAFs.
                # Reduced motion leaves the 200 and 400 ms delays intact.
                steps.append({"advanceMs": (401 if action in ("Enter","Delete","Escape") else 120)})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme="light", scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = ruvis_pin.run_matrix(cli, renderer, "rufluent-toast", path, out / f"{name}.trace.json", *entry)
    (out / f"{name}.stderr.log").write_bytes(proc.stderr)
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
            assert a.size == b.size == (400*scale,480*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        nodes = trees[i]["elements"]
        def check(name, actual, expected):
            if actual != expected:
                report["issues"].append([key,i,name,actual,expected])
        check("history",[n["label"] for n in nodes if (n["label"] or "").startswith("Requests ")],[state["history"]])
        focus=state["focus"]
        if live:
            items=[[n["role"].lower(),n["label"],n["description"] or "",n["focused"]]
                   for n in sorted(nodes,key=lambda el:el["template"]) if n["role"] in ("List","ListItem")]
            check("items",items,state["items"])
            focus=next((name for role,name,_,active in state["items"] if active),focus)
        check("focus",[n["label"] for n in nodes if n["focused"]],[focus] if focus else [])
        ordered=sorted(nodes,key=lambda n:n["template"])
        names=[n["label"] for n in ordered if n["role"]=="Button"]
        check("button order",names,[b["text"] for b in state["boxes"] if b["cls"]=="fui-Button"])
        check("AX buttons",sorted(names),sorted(state["buttons"]))
        def index(kind, label):
            matches=[j for j,n in enumerate(ordered) if n["type"]==kind and n["label"]==label]
            assert len(matches)==1,(kind,label)
            return matches[0]
        if live:
            roots=[j+1 for j,n in enumerate(ordered) if n["role"]=="ListItem"]
            titles=[index("text",name)-1 for role,name,_,_ in state["items"] if role=="listitem"]
        else:
            titles=[index("text",label)-1 for label in ("Upload complete","New file","Offline")]
            roots=[titles[0]-1,index("button","Open")-4,titles[2]-1]
        for j,box in enumerate(state["boxes"]):
            cls=box["cls"]
            if cls=="fui-Toaster":
                k=next(pos for pos,node in enumerate(ordered) if node["role"]=="List")
            elif cls=="fui-ToastContainer":
                k=roots[0]-1
            elif cls=="fui-Toast":
                k=roots.pop(0)
                if live:
                    # The list item owns a clipping wrapper around the toast grid.
                    # Keep the original wrapper check and measure the grid itself too.
                    assert ordered[k-1]["role"] == "ListItem" and ordered[k]["type"] == "div"
                    geometry(i, f"{j}-clip", ordered[k]["layoutBounds"], box)
                    k += 1
            elif cls=="fui-ToastTitle":
                k=titles.pop(0)
            elif cls=="fui-ToastTitle__media":
                k=index("button","Open")-3
            elif cls=="fui-ToastTitle__action":
                k=index("button",box["text"])-(2 if live else 1)
            elif cls=="fui-ToastFooter":
                k=index("button","Save")-1
            elif cls=="fui-Button":
                k=index("button",box["text"])
            elif cls in ("fui-ToastBody","fui-ToastBody__subtitle"):
                k=index("text",box["text"])-1
            else:
                raise ValueError(cls)
            assert ordered[k]["type"]==("button" if cls=="fui-Button" else "div")
            name=f"{j}-{cls}"
            geometry(i,name,ordered[k]["layoutBounds"],box)
            x,y,r,b=edges(box)
            pad=12 if cls=="fui-Toast" else 2
            regions[name]=diff.crop(tuple(round(v*scale) for v in (x-pad,y-pad,r+pad,b+pad)))
        assert not roots and not titles and len(state["boxes"])==(3+bool(items)+6*(len(items)-1 if items else 0) if live else 17)
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


source = Path("examples/toast/src") / ("Live.rv" if live else "App.rv")
captures = []
for theme in ("light", "dark"):
    group = [job for job in jobs if job["id"].startswith(theme+"-")]
    captures.extend(run(group, theme+"-matrix", themed_source(source, theme)))
for job, steps in zip(jobs, captures, strict=True):
    compare(job["id"], job["scale"], steps)
def clock_cases():
    entered = [{"advanceMs": 200}, {"advanceMs": 1}]
    start = [{"key": "Tab"}, {"key": "Enter"}] + entered
    enter = [{"key": "Tab"}, {"key": "Tab"}]
    leave = [{"key": "Tab"}, {"assertFocused": "Close Inbox"},
             {"key": "Tab"}, {"assertFocused": "After"}]
    hover = {"pointerMove": [128, 415]}
    away = {"pointerMove": [4, 4]}
    wait = [{"advanceMs": 1500}, {"assertVisible": "Close Inbox"}]

    def boundary(ms, item="Inbox"):
        return [{"advanceMs": ms - 1}, {"assertVisible": "Close " + item},
                {"tree": True}, {"advanceMs": 1}, {"tree": True},
                {"advanceMs": 1}, {"tree": True}, {"advanceMs": 399}, {"tree": True},
                {"advanceMs": 1}, {"assertHidden": "Close " + item}, {"tree": True}]

    partial = start + [{"advanceMs": 400}]
    return {
        "Timed": {
            "plain": start + boundary(1200),
            "focus": partial + enter + wait + leave + boundary(800),
            "hover": partial + [hover] + wait + [away] + boundary(800),
            "both": partial + enter + [hover] + wait + [away] + wait + leave + boundary(800),
        },
        "Durations": {
            "default": [{"click": "Retry"}] + entered + boundary(3000, "Upload"),
            "override": [{"click": "Notify"}] + entered + boundary(600),
        },
    }


if sys.argv[4:] == ["--live"]:
    report["clocks"] = {}
    for entry, scenarios in clock_cases().items():
        matrix = []
        for name, sequence in scenarios.items():
            path = out / f"{name}.json"
            path.write_text(json.dumps(sequence, indent=2))
            matrix.append(dict(id=name, scenario=str(path), motion="reduce"))
        traces = run(matrix, entry, f"examples/toast/src/{entry}.rv")
        for (name, sequence), trace in zip(scenarios.items(), traces, strict=True):
            assert len(trace) == len(sequence), name
            trees = [s["elements"] for s in trace if s["action"]=="tree"]
            labels = [[n["label"] for n in nodes if n["role"]=="ListItem"] for nodes in trees]
            assert len(labels)==5 and labels[:4]==[["Upload" if name=="default" else "Inbox"]]*4 and not labels[-1], (name,labels)
            timer_counts = [
                sum(n["type"] == "span" and n["role"] is None and not n["label"]
                    and n["layoutBounds"]["width"] == n["layoutBounds"]["height"] == 1
                    for n in nodes)
                for nodes in trees
            ]
            # Timer mounted through t-1, removed exactly at timeout. The list item stays
            # mounted throughout the whole exit before the producer receives dismissal.
            assert timer_counts == [1,0,0,0,0], (name,timer_counts)
            report["clocks"][name] = dict(steps=len(trace),times=[-1,0,1,400,401],items=labels,timers=timer_counts)
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print("Clock checks", report["clocks"])

sys.exit(int(bool(report["issues"])))
