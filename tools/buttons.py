"""Compare RButton and RToggleButton with the React button matrix."""
import hashlib
import json
from pathlib import Path
import sys
from visual_matrix import VisualMatrix
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
argv = sys.argv[1:]
toggle = "--toggle" in argv
if toggle:
    argv.remove("--toggle")
suite = "toggles" if toggle else "buttons"
matrix = VisualMatrix(suite, argv)
reference = matrix.args.reference
root = matrix.root
report = matrix.report


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def plan(key):
    theme, ratio = key.split("-")
    scale = int(ratio)
    web = json.loads((reference / f"{key}.json").read_bytes())
    states = web["states"]
    assert web["version"]=="9.75.0" and len(states)==15
    rows = {r["label"]:r for r in states["rest"]["rows"]}
    assert len(rows)==60
    steps = json.loads(Path(f"examples/{suite}/test.json").read_bytes())

    starts = {"rest": 0}

    def shot(name):
        state = states[name]
        if toggle and name != "rest":
            starts[name] = len(steps)
            steps.extend({"inspect":row["label"]} for row in state["rows"])
        steps.append({"screenshot":(root/f"{key}-{name}.png").as_posix()})
        if state["events"]:
            steps.append({"assertVisible":"".join(state["events"])})
        if state["focus"]:
            steps.append({"assertFocused":state["focus"]})
        elif name in ("D14-press","end"):
            steps.append({"assertFocused":None})

    shot("rest")
    for label,r in rows.items():
        if not r["disabled"]:
            steps.extend([{"key":"Tab"},{"assertFocused":label}])
        if label==states["focus"]["focus"]:
            break
    shot("focus")
    steps.append({"key":"Space"})
    for label in ("A2","B5","C8","A11","B14","D14"):
        r=rows[label]
        pt=[round(r["x"]+r["width"]/2),round(r["y"]+r["height"]/2)]
        steps.append({"pointerMove":pt})
        shot(label+"-hover")
        steps.append({"pointerDown":pt})
        shot(label+"-press")
        steps.append({"pointerUp":pt})
    shot("end")
    if toggle:
        controlled=json.loads((reference / f"{key}-controlled.json").read_bytes())
        assert [row["label"] for row in controlled]==["A11","A12","A12"]
        for row in controlled:
            assert row["pressed"]=="false"
            steps.extend([{"click":row["label"]},{"assertSemantics":{"label":row["label"],"role":"Button","ariaPressed":False}}])
        steps.append({"assertVisible":"Rejected 2"})
    matrix.add(key, theme, scale, steps)
    return key, scale, states, starts, steps


def compare(data, key, scale, states, starts, steps):
    assert len(data["steps"]) == len(steps)
    assert all(s["ok"] and s["action"] in a for s, a in zip(data["steps"], steps, strict=True))
    assert not data["requiresVm"] and data["behavior"] == "rust"
    case=report["cases"][key]={"steps":len(steps),"frames":{},"maxEdge":0}
    for name,start in starts.items():
        inspections=data["steps"][start:start+60]
        if len(inspections)!=60:
            report["issues"].append([key,name,"incomplete"])
            continue
        for step,row in zip(inspections,states[name]["rows"],strict=True):
            label=row["label"]
            sem=step["semantics"]
            assert (sem["role"],sem["name"],sem["disabled"],sem["accessibilityHidden"])==("Button",label,row["disabled"],False)
            if toggle:
                assert row["pressed"] in ("true","false")
                if sem.get("ariaPressed") is not (row["pressed"]=="true"):
                    report["issues"].append([key,name,label,"ariaPressed",sem.get("ariaPressed"),row["pressed"]])
            change=max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]),edges(row)))
            case["maxEdge"]=max(change,case["maxEdge"])
            if change>1:
                report["issues"].append([key,name,label,"layout",change])
    for name,state in states.items():
        path=reference/f"{key}-{name}.png"
        assert state["frames"]==[hashlib.sha256(path.read_bytes()).hexdigest()]*5
        if not (root/path.name).exists():
            report["issues"].append([key,name,"missing"])
            continue
        a,b=[Image.open(p).convert("RGB") for p in (path,root/path.name)]
        assert a.size==b.size
        diff=ImageChops.difference(a,b)
        diff.save(matrix.out/f"{key}-{name}-diff.png")
        red,green,blue=diff.split()
        maximum=ImageChops.lighter(ImageChops.lighter(red,green),blue)
        frame=case["frames"][name]={"exact":sum(maximum.histogram()[1:]),"regions":{}}
        regions = matrix.regions(path, scale, reference / f"{key}.json", f"/states/{name}")
        for row in state["rows"]:
            label=row["label"]
            x,y,r,b=edges(row)
            crop=maximum.crop(tuple(round(n*scale) for n in (x-4,y-4,r+4,b+4)))
            fraction=sum(crop.histogram()[9:])/(crop.width*crop.height)
            points=[(x,(y+b)/2),(r-1/scale,(y+b)/2),((x+r)/2,y),((x+r)/2,b-1/scale),(x+row["height"]/2,y+5)]
            regions.append(dict(name=label, box=[x-4, y-4, r-x+8, b-y+8], probes=points))
            peak=max(max(diff.getpixel((round(i*scale),round(j*scale)))) for i,j in points)
            frame["regions"][label]=dict(fraction=fraction,flatPeak=peak)
            if fraction>0.01 or peak>1:
                report["issues"].append([key,name,label,fraction,peak])
    print(key,case["steps"],case["maxEdge"],case["frames"]["rest"]["exact"],len(report["issues"]))


plans = [plan(key) for key in ("light-1", "light-2", "dark-1", "dark-2")]
results = matrix.run(source=Path(f"examples/{suite}/src/App.rv"))
for profile in plans:
    compare(results[profile[0]], *profile)
matrix.finish()
if report["issues"]:
    print(report["issues"][:5])
    sys.exit(1)
