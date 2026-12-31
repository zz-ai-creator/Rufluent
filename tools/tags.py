"""Run native tags against stable React frames and Chromium AX records."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import argparse
import sys
from visual_matrix import VisualMatrix

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
variants = parser.add_mutually_exclusive_group()
variants.add_argument("--compact", action="store_true")
variants.add_argument("--controlled", action="store_true")
flags, argv = parser.parse_known_args()
compact, controlled = flags.compact, flags.controlled
matrix = VisualMatrix("tags", argv)
reference, out, report = matrix.args.reference, matrix.root, matrix.report
scenario = json.loads(Path("examples/tags/controlled.json" if controlled else "examples/tags/test.json").read_bytes())


def edges(b):
    return b["x"], b["y"], b["x"]+b["width"], b["y"]+b["height"]


def collect(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    states = web["states"]
    assert web["version"] == "9.75.0" and len(states) == (1 if compact else 13 if controlled else 22)
    if not compact:
        assert states[-1]["history"] == ("History BACCD." if controlled else "History -C-D-A+E-E+F-F-A.")
    steps, checks = [{"tree": True}], []
    for i, state in enumerate(states):
        if i:
            action, focus, history = scenario[(i-1)*3:i*3]
            kind = state["action"]
            pointer = {"hover":"pointerMove","down":"pointerDown","up":"pointerUp"}
            assert action == ({pointer[kind]:[56,80]} if kind in pointer else {"key":kind})
            assert focus == {"assertFocused":next(n["name"] for n in state["ax"] if n.get("focused"))}
            assert history == {"assertVisible":state["history"]}
            steps.extend([action,focus,history])
        for n in state["ax"]:
            checks.append((len(steps),i,n))
            steps.append({"inspect":{"role":n["role"].capitalize(),"label":n["name"]}})
        steps.append({"screenshot":(out/f"{key}-{i}.png").as_posix()})
    matrix.add(key, theme, scale, steps, "reduce")
    return key, scale, states, steps, checks


def compare(data, key, scale, states, steps, checks):
    assert data["steps"][0]["action"] == "tree"
    elements = data["steps"][0]["elements"]
    boxes = states[0]["boxes"]
    ax = states[0]["ax"]
    assert (len(boxes), len(ax)) == ((8, 6) if compact else (10, 6) if controlled else (26, 18))
    buttons = [n for n in elements if n["role"] == "Button"]
    groups = [n for n in elements if n["role"] == "Toolbar"]
    assert (len(buttons), len(groups)) == ((4, 2) if compact or controlled else (13, 5))
    for native,role in [(buttons,"button"), (groups,"toolbar")]:
        assert sorted(n["label"] for n in native) == sorted(n["name"] for n in ax if n["role"] == role)
    # The host snapshot is preorder. Static tags wrap their two text spans,
    # and an InteractionTag directly precedes its primary button.
    nodes = []
    groups_iter, buttons_iter = iter(groups), iter(buttons)
    for b in boxes:
        if b["tag"] == "svg":
            node = elements[elements.index(nodes[-1])+1]
            assert not node["role"] and not node["label"]
        elif b["kind"] == "fui-TagGroup":
            node = next(groups_iter)
        elif b["tag"] == "button":
            node = next(buttons_iter)
            assert node["label"] == (b["text"] or nodes[-1]["label"]+" Remove")
        elif b["kind"] == "fui-InteractionTag":
            primary = next(n for n in buttons if n["label"] == b["text"])
            node = elements[elements.index(primary)-1]
        else:
            title = next(i for i,n in enumerate(elements)
                         if n["type"] == "span" and n["label"] and b["text"].startswith(n["label"]))
            node = elements[title-2]
        assert node["type"] == ("div" if b["tag"] == "svg" else b["tag"])
        nodes.append(node)
    metrics = report["cases"][key] = {"maxEdge":0, "boxes":0, "regions":{}}

    def geometry(i, name, actual, expected):
        delta = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        metrics["boxes"] += 1
        if delta > 1:
            report["issues"].append([key,i,name,"geometry",delta])

    by_name = {}
    for j,(node,b) in enumerate(zip(nodes, boxes)):
        geometry(0, j, node["layoutBounds"], b)
        if node["role"]:
            by_name[node["label"]] = j
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
    assert all(s["action"] in a for s,a in zip(data["steps"],steps))
    metrics["steps"] = len(steps)
    for j,i,n in checks:
        step = data["steps"][j]
        sem = step["semantics"]
        assert (sem["name"], sem["role"]) == (n["name"], n["role"].capitalize())
        assert not sem["accessibilityHidden"]
        assert sem["disabled"] == n.get("disabled",False)
        assert sem["focused"] == n.get("focused",False)
        if n["role"] == "toolbar":
            assert sem["orientation"] == n["orientation"]
        else:
            assert sem.get("ariaPressed") == {"true":True,"false":False,None:None}[n.get("pressed")]
        geometry(i,n["name"],step["layoutBounds"],states[i]["boxes"][by_name[n["name"]]])
    for i,state in enumerate(states):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == ((240*scale,120*scale) if compact else (480*scale,320*scale))
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        crops = {"viewport":diff}
        zones = matrix.regions(reference/shot, scale, reference/f"{key}.json", f"/states/{i}")
        for j,box in enumerate(state["boxes"]):
            x,y,right,bottom = edges(box)
            zones.append(dict(name=str(j), box=[x,y,right-x,bottom-y], probes=[]))
            for pad in (0, 3, 4):
                crops[f"{j}+{pad}"] = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), pad))
        results = metrics["regions"][i] = {}
        for name,region in crops.items():
            over = sum(region.histogram()[9:])
            results[name] = [over,region.getextrema()[1]]
            if over > .01*region.width*region.height:
                report["issues"].append([key,i,name,"pixels",over])


def check_removal():
    params = [str(matrix.args.cli), str(matrix.args.renderer), str(reference)]
    if matrix.args.recheck:
        capture = json.loads((out/"report.json").read_bytes())["removal"]
        params.extend(["--recheck", capture])
    other = VisualMatrix("tags", params, prefix="tags-removal")
    actions = json.loads(Path("examples/tags/removal.json").read_bytes())
    for theme,scale in profiles:
        other.add(f"{theme}-{scale}", theme, scale, actions, "reduce")
    report["removal"] = str(other.root)
    for key,removal in other.run(source="examples/tags/src/Removal.rv").items():
        assert removal["behavior"] == "rust" and not removal["requiresVm"]
        assert len(removal["steps"]) == 18 and all(s["ok"] for s in removal["steps"])
        assert all(step["action"] in action for step,action in zip(removal["steps"],actions,strict=True))
        found = [s["semantics"] for s in removal["steps"] if s["action"] == "inspect"]
        assert [(s["role"], s["name"], s["disabled"], s.get("ariaPressed")) for s in found] == [
            ("Toolbar", "Archived", True, None), ("Button", "Closed", True, None),
            ("Button", "In review", False, False), ("Button", "In review", False, True),
            ("Button", "Internal", False, None)]
        report["cases"][key]["removalSteps"] = len(removal["steps"])
    other.finish()


profiles = [(theme,scale) for theme in ("light","dark") for scale in (1,2)]
jobs = [collect(theme,scale) for theme,scale in profiles]
source = "examples/tags/src/" + ("Compact.rv" if compact else "Controlled.rv" if controlled else "App.rv")
results = matrix.run(source=source)
for job in jobs:
    compare(results[job[0]], *job)
if not compact and not controlled:
    check_removal()
matrix.finish()
for key,metrics in report["cases"].items():
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)
sys.exit(int(bool(report["issues"])))
