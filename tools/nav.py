"""Compare Nav on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
import ruvis_pin

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:4])
mode = sys.argv[4] if len(sys.argv)==5 else "--medium"
assert mode in ("--medium","--split","--split-toggle","--apps","--drawer","--tabbable","--small","--controlled","--categories","--exclusive","--locked") and len(sys.argv) <= 5
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="nav-"+mode[2:]+"-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = ["start","Tab","Tab","ArrowDown","Tab","Enter","Space","Tab","Enter","Tab","Shift+Tab","Shift+Tab"]
for y in ([114,142,170,207] if mode=="--small" else [120,160,200,249]):
    actions.extend([[140,y],"down","up"])
actions += [[620,390],"Shift+Tab"]
if mode in ("--categories","--exclusive","--locked"):
    actions = ["start","Tab","Tab","Tab","Enter","Tab","Space","Shift+Tab","Space","Enter",
               "Tab","Tab","Enter","Tab","Space","Tab","Enter","Shift+Tab","Enter","Tab","Tab","Shift+Tab"]
if mode in ("--drawer","--tabbable"):
    actions = ["start","Tab","Tab","ArrowUp","ArrowDown","ArrowDown","Enter","End","Space","Home","Tab","Tab","Shift+Tab","Shift+Tab","ArrowUp","Tab"]
if mode=="--apps":
    actions=["start","Tab","Tab","Enter","Tab","Space","Tab","Enter","Space","Tab","Shift+Tab"]
    for point in [[36,83],[137,117],[137,155],[137,193]]:
        actions.extend([point,"down","up"])
if mode=="--split":
    actions=["start","Tab","Tab","Tab","Enter","Tab","Space","Tab","Shift+Tab","Shift+Tab"]
    for point in [[126,128],[246,128],[140,168]]:
        actions.extend([point,"down","up"])
if mode=="--split-toggle":
    actions=["start","Tab","Tab","Tab","Enter","Tab","Space","Enter","Tab","Tab","Space",
             "Tab","Tab","Enter","Tab","Tab","Space","Enter","Tab","Enter","Tab","Shift+Tab"]
    for point in [[126,128],[246,128],[246,168],[246,208],[246,248],[140,288]]:
        actions.extend([point,"down","up"])
    actions.append([620,390])
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["mode"]==mode and web["version"] == "9.75.0" and len(web["states"]) == len(actions)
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
            # nav.cjs and nav-toggle.cjs wait for the final transition frame.
            # nav_split_motion.py samples the intermediate states separately.
            steps.append({"advanceMs": 150})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    env = ruvis_pin.environment(renderer)
    proc = subprocess.run([cli, "test", "-p", "rufluent-nav", *entry, "--engine", "native",
                           *ruvis_pin.renderer_args(renderer), "--matrix", path, "--json"],
                          capture_output=True, env=env)
    trace = out / f"{name}.trace.json"
    trace.write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert "cases" in data, data.get("diagnostics",out)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    ruvis_pin.record_hosts(data, renderer, env, out / "ruvis-pin.json", trace)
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
            assert a.size == b.size == (640*scale,420*scale)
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
        check("focus",[n["label"] for n in nodes if n["focused"]],[state.get("activeLabel") or state["focus"]] if state.get("activeLabel") or state["focus"] else [])
        for role in ("Button","Navigation","Heading","Separator","Link"):
            native=[n for n in nodes if n["role"]==role]
            web=[n for n in state["ax"] if n["role"]==role.lower()]
            check(role+" names",sorted(n["label"] or "" for n in native),sorted(n["name"] for n in web))
            for node in native:
                for other in web:
                    if (node["label"] or "")==other["name"]:
                        for flag in ("focused","disabled"):
                            check(other["name"]+" "+flag,node[flag],other["attrs"].get(flag,False))
        check("item order",[n["label"] for n in sorted(nodes,key=lambda n:(n["layoutBounds"]["y"],n["layoutBounds"]["x"])) if n["role"] in ("Button","Link") and n["label"] not in ("Before","After")],
              [b["text"] for b in state["boxes"] if b["tag"] in ("button","a")])
        if mode in ("--drawer","--tabbable"):
            # In template order the header precedes its title, the body
            # precedes the first item wrapper, and the footer wraps Profile.
            ordered=sorted(nodes,key=lambda node:node["template"])
            for title,label,offset,part in zip(("header","body","footer"),("Projects","Home","Profile"),
                                              (1,2,2),state["parts"],strict=True):
                pos=next(j for j,node in enumerate(ordered) if node["label"]==label)
                container=ordered[pos-offset]
                assert container["type"]=="div"
                geometry(i,title,container["layoutBounds"],part)
                x,y,r,b=edges(part)
                regions[title]=diff.crop(tuple(round(v*scale) for v in (x,y,r,b)))
        for box in state["boxes"]:
            tag=box["tag"]
            if mode=="--apps" and tag=="div":
                title=next(n for n in nodes if n["label"]==box["text"])
                ordered=sorted(nodes,key=lambda n:n["template"])
                panel=ordered[ordered.index(title)-1]
                assert panel["type"]=="div" and panel["role"] is None
                geometry(i,"static",panel["layoutBounds"],box)
                x,y,r,b=edges(box)
                regions["static"]=diff.crop(tuple(round(v*scale) for v in (x,y,r,b)))
                continue
            role={"h3":"Heading","nav":"Navigation","button":"Button","a":"Link","div":"Separator"}[tag]
            name=box["text"] if role in ("Button","Link","Heading") else role
            matches=[n for n in nodes if n["role"]==role and (role not in ("Button","Link") or n["label"]==name)]
            check(name+" count",len(matches),1)
            if len(matches)==1:
                n=matches[0]
                geometry(i,name,n["layoutBounds"],box)
                if role in ("Button","Link"):
                    check(name+" current",n.get("current"),box["current"])
                    if mode == "--split-toggle":
                        pressed = box["pressed"]
                        assert pressed in (None, "true", "false")
                        control, = [item for item in state["ax"] if item["name"] == name and item["role"] == "button"]
                        assert control["attrs"].get("pressed") == pressed
                        check(name+" pressed",n.get("ariaPressed"),None if pressed is None else pressed == "true")
                    if box.get("expanded") is not None:
                        check(name+" expanded",n["expanded"],box["expanded"]=="true")
                    check(name+" href",n.get("href"),box["href"])
            x,y,r,b=edges(box)
            regions[name]=diff.crop(tuple(round(v*scale) for v in (x-4,y-4,r+4,b+4)))
            if box["current"]=="page":
                top=y+(box["height"]-20)/2
                regions["indicator"]=diff.crop(tuple(round(v*scale) for v in (x-7,top-1,x-1,top+21)))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


fixture = {"--split":"Split","--split-toggle":"SplitToggle","--apps":"Apps","--drawer":"Drawer","--tabbable":"Tabbable","--medium":"","--small":"Small","--controlled":"Controlled","--categories":"Categories","--exclusive":"Exclusive","--locked":"Locked"}[mode]
entry = [f"examples/nav/src/{fixture}.rv"] if fixture else []
for job, steps in zip(jobs, run(jobs,"matrix",*entry), strict=True):
    compare(job["id"], job["scale"], steps)
sys.exit(int(bool(report["issues"])))
