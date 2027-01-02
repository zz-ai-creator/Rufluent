"""Compare native single-line and multiline editors with Fluent UI React."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from gallery_regions import collect
from visual_matrix import VisualMatrix
import sys
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")
parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("cli")
parser.add_argument("renderer")
parser.add_argument("reference")
parser.add_argument("--textarea", action="store_true")
parser.add_argument("--history", action="store_true", help="Require measured browser output rectangles")
parser.add_argument("--recheck", type=Path, help="Verify a saved native matrix offline")
args = parser.parse_args()
multiline = args.textarea
suite = "textareas" if multiline else "inputs"
argv = [args.cli, args.renderer, args.reference]
if args.recheck:
    argv.extend(["--recheck", str(args.recheck)])
matrix = VisualMatrix(suite, argv)
root, reference, report = matrix.root, matrix.args.reference, matrix.report
# stable.cjs waits for finite transitions. Preserve the original clock for archived traces.
settle = not args.recheck or any("advanceMs" in action for action in
                                 json.loads((root / "light-1.json").read_bytes()))
plans = []


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


def chromatic_mask(image):
    red, green, blue = image.split()
    return ImageChops.lighter(ImageChops.difference(red, green), ImageChops.difference(green, blue))


def editor_stats(box, scale, reference_mask, native_mask, difference):
    # Interior diagnostics only. The gate still uses the complete field and focus margin.
    x, y, right, bottom = edges(box)
    area = tuple(round(v * scale) for v in (x + 3, y + 3, right - 3, bottom - 3))
    web, native, diff = (plane.crop(area).histogram() for plane in (reference_mask, native_mask, difference))
    return dict(webNonGray=sum(web[1:]), nativeNonGray=sum(native[1:]),
                exactDifferences=sum(diff[1:]), overEight=sum(diff[9:]))


for key in ("light-1","light-2","dark-1","dark-2"):
    theme, ratio = key.split("-")
    scale = int(ratio)
    web = json.loads((reference / f"{key}.json").read_bytes())
    if args.history and web.get("history") is not True:
        raise ValueError("Use a browser reference captured with --history")
    measured = web.get("history", False)
    assert type(measured) is bool
    if not measured:
        assert all("history" not in state for state in web["states"].values())
    assert report.setdefault("measuredHistory", measured) == measured
    states = web["states"]
    assert web["version"]=="9.75.0" and len(states)==7
    rows = {r["label"]:r for r in states["rest"]["rows"]}
    assert len(rows)==(36 if multiline else 48)
    assert [s["inspect"] for s in json.loads(Path(f"examples/{suite}/test.json").read_bytes())]==list(rows)

    def shot(name):
        state = states[name]
        if state["focus"]:
            steps.append({"assertFocused":state["focus"]})
        if measured:
            assert bool(state["events"]) == ("history" in state)
            if state["events"]:
                assert state["history"]["text"] == "".join(
                    value.replace("\n", "/") + "|" for _, value in state["events"])
        if state["events"]:
            steps.append({"assertVisible":"".join(value.replace("\n","/")+"|" for _,value in state["events"])})
        if settle:
            steps.append({"advanceMs": 300})
        steps.append({"screenshot":(root/f"{key}-{name}.png").as_posix()})
        steps.extend({"inspect":r["label"]} for r in state["rows"])

    steps=[]
    shot("rest")
    steps.extend([{"key":"Tab"},{"type":"A"},{"assertSelection":{"label":"Normal1","display":"A","caret":1}}])
    if multiline:
        steps.extend([{"key":"Enter"},{"assertSelection":{"label":"Normal1","display":"A\n","caret":2}}])
    steps.append({"type":"B"})
    shot("edit")
    steps.extend([{"key":"Tab"},{"type":"x"}])
    shot("locked")
    steps.append({"key":"Tab"})
    shot("invalid")
    for label in (("Normal4","Normal7","Normal9") if multiline else ("Normal5","Normal9","Normal11")):
        r=rows[label]["editor"]
        pt=[round(r["x"]+r["width"]/2),round(r["y"]+r["height"]/2)]
        steps.extend([{"pointerMove":pt},{"pointerDown":pt},{"pointerUp":pt},{"type":"F"}])
        shot(label)
    matrix.add(key, theme, scale, steps)
    plans.append((key, scale, states, steps))

results = matrix.run()
for key, scale, states, steps in plans:
    data = results[key]
    assert not data["requiresVm"] and data["behavior"]=="rust"
    if data["ok"]:
        assert len(data["steps"])==len(steps) and all(s["ok"] for s in data["steps"])
    case=report["cases"][key]={"steps":len(steps),"frames":{},"maxEdge":0}
    inspected=iter(s for s in data["steps"] if s["action"]=="inspect" and s["ok"])
    for name,state in states.items():
        for row in state["rows"]:
            step=next(inspected,None)
            if step is None:
                report["issues"].append([key,name,"missing inspect"])
                break
            label=row["label"]
            sem=step["semantics"]
            assert step["label"]==label and sem["name"]==label and sem["role"]=="TextInput"
            if sem["multiline"] != multiline or sem["focused"] != (label == state["focus"]):
                report["issues"].append([key,name,label,"editor semantics",sem["multiline"],sem["focused"]])
            for prop in ("readOnly","disabled","invalid","placeholder","value"):
                if sem[prop]!=row[prop]:
                    report["issues"].append([key,name,label,prop,sem[prop],row[prop]])
            for prop in ("fontSize","lineHeight","fontWeight"):
                if step["style"].get(prop)!=float(row[prop].removesuffix("px")):
                    report["issues"].append([key,name,label,prop,step["style"].get(prop),row[prop]])
            change=max(abs(a-b) for a,b in zip(edges(step["layoutBounds"]),edges(row["editor"])))
            case["maxEdge"]=max(change,case["maxEdge"])
            if change>1:
                report["issues"].append([key,name,label,"layout",change])
        path=reference/f"{key}-{name}.png"
        assert state["frames"]==[hashlib.sha256(path.read_bytes()).hexdigest()]*5
        if not (root/path.name).exists():
            report["issues"].append([key,name,"missing"])
            continue
        a,b=[Image.open(p).convert("RGB") for p in (path,root/path.name)]
        assert a.size==b.size
        zones = matrix.regions(path, scale, reference / f"{key}.json", f"/states/{name}/frames")
        recorded, skipped = collect(state, *a.size, scale)
        assert not skipped and len(recorded) == 2 * len(state["rows"]) + int("history" in state)
        zones.extend(recorded)
        web_mask,native_mask=chromatic_mask(a),chromatic_mask(b)
        diff=ImageChops.difference(a,b)
        diff.save(matrix.out/f"{key}-{name}-diff.png")
        red,green,blue=diff.split()
        maximum=ImageChops.lighter(ImageChops.lighter(red,green),blue)
        frame=case["frames"][name]={"exact":sum(maximum.histogram()[1:]),"regions":{}}
        if "history" in state:
            bounds = edges(state["history"])
            assert all(math.isfinite(n) for n in bounds)
            box = tuple(round(n * scale) for n in bounds)
            assert 0 <= box[0] < box[2] <= maximum.width and 0 <= box[1] < box[3] <= maximum.height
            log = maximum.crop(box)
            over = sum(log.histogram()[9:])
            frame["history"] = dict(bounds=box, over8=over, pixels=log.width * log.height,
                                    webNonGray=sum(web_mask.crop(box).histogram()[1:]),
                                    nativeNonGray=sum(native_mask.crop(box).histogram()[1:]))
            if over * 100 > log.width * log.height:
                report["issues"].append([key, name, "history", over])
        for row in state["rows"]:
            label=row["label"]
            x,y,r,b=edges(row["root"])
            crop=maximum.crop(tuple(round(n*scale) for n in (x-4,y-4,r+4,b+4)))
            fraction=sum(crop.histogram()[9:])/(crop.width*crop.height)
            points=[(x,(y+b)/2),(r-1/scale,(y+b)/2),((x+r)/2,y),((x+r)/2,b-1/scale),(r-8,y+5)]
            peak=max(max(diff.getpixel((round(i*scale),round(j*scale)))) for i,j in points)
            interior=editor_stats(row["editor"],scale,web_mask,native_mask,maximum)
            frame["regions"][label]=dict(fraction=fraction,flatPeak=peak,editor=interior)
            if multiline:
                # Default Fluent Textarea has no resize grip. Exclude the rounded border.
                _, _, right, bottom = edges(row["editor"])
                box = [right-10, bottom-10, 8, 8]
                grip = maximum.crop(tuple(round(v*scale) for v in (right-10, bottom-10, right-2, bottom-2)))
                grip_peak = grip.getextrema()[1]
                zones.append({"name": label + " resize corner", "box": box})
                frame["regions"][label]["resizeCornerPeak"] = grip_peak
                if grip_peak > 8:
                    report["issues"].append([key, name, label, "resize corner", grip_peak])
            if fraction>0.01 or peak>1:
                report["issues"].append([key,name,label,fraction,peak])
    print(key,case["steps"],case["maxEdge"],case["frames"]["rest"]["exact"],len(report["issues"]))
matrix.finish()
if report["issues"]:
    print(report["issues"][:5])
    sys.exit(1)
