"""Compare tooltip focus, naming, description, geometry and paint with Fluent UI."""
import json
import sys
from PIL import Image, ImageChops, ImageDraw
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("tooltips")
reference = matrix.args.reference
out = matrix.root
report = matrix.report
issues = report["issues"]


def collect(theme,scale):
    key = f"{theme}-{scale}"
    data = json.loads((reference/(key+".json")).read_bytes())
    states = data["states"]
    assert data["version"]=="9.75.0" and len(states)==12
    assert states[-1]["changes"]==["Save+","Save-","Copy+","Copy-","Info+","Info-",
                                    "Save+","Save-","Copy+","Save+","Copy-","Save-"]
    titles = ("Save changes","Copy link","More information")
    steps,index = [],[]
    for i,state in enumerate(states):
        if "point" in state:
            steps.append({"pointerMove":state["point"]})
        elif i:
            steps.append({"key":state["action"]})
        steps.append({"advanceMs":380})
        visible = [item["name"] for item in state["items"] if item["role"]=="tooltip"]
        for title in titles:
            if title not in visible:
                steps.append({"assertHidden":{"label":title,"role":"Tooltip"}})
        index.append(len(steps))
        steps.extend({"inspect":{"label":item["name"],"role":item["role"].title()}} for item in state["items"])
        steps.append({"screenshot":(out/f"{key}-{i}.png").as_posix()})
    matrix.add(key,theme,scale,steps,motion="reduce")
    return key,scale,states,steps,index


def compare(result,key,scale,states,steps,index):
    assert result["behavior"]=="rust" and not result["requiresVm"]
    assert all(s["ok"] and s["action"] in action for s,action in zip(result["steps"],steps,strict=True))
    for i,state in enumerate(states):
        name = f"{key}-{i}"
        src = reference/(name+".png")
        assert state["hashes"]==[digest(src)]*5
        regions = matrix.regions(src,scale,reference/(key+".json"),f"/states/{i}")
        web,native = [Image.open(path).convert("RGB") for path in (src,out/src.name)]
        assert web.size==native.size==(600*scale,260*scale)
        r,g,b = ImageChops.difference(web,native).split()
        diff = ImageChops.lighter(r,ImageChops.lighter(g,b))
        rows = report["cases"][name] = {}
        assert len(state["items"]) in (4,5)
        mask = Image.new("L",web.size,255)
        for j,item in enumerate(state["items"]):
            step = result["steps"][index[i]+j]
            sem = step["semantics"]
            label = item["name"]
            regions.append(dict(name=item["role"]+" "+label,box=item["bounds"],probes=[]))
            assert sem["name"]==label and sem["role"].lower()==item["role"],(name,item,sem)
            assert sem["focused"]==item["focused"],(name,label,sem)
            assert sem["description"]==item["description"],(name,label,sem)
            x,y,w,h = item["bounds"]
            box = step["layoutBounds"]
            a,c = box["x"],box["y"]
            delta = max(abs(a-x),abs(c-y),abs(a+box["width"]-x-w),abs(c+box["height"]-y-h))
            if delta>1:
                issues.append([name,label,"geometry",delta])
            rect = tuple(round(v*scale) for v in (x,y,x+w,y+h))
            left,top,right,bottom = rect
            ImageDraw.Draw(mask).rectangle((left,top,right-1,bottom-1),fill=0)
            crop = diff.crop(rect)
            over = sum(crop.histogram()[9:])
            rows[item["role"]+" "+label] = {"maxEdge":delta,"over":over,"peak":crop.getextrema()[1]}
            if over>crop.width*crop.height*.01:
                issues.append([name,label,"pixels",over])
        exterior = ImageChops.multiply(mask,diff)
        over = sum(exterior.histogram()[9:])
        count = mask.histogram()[255]
        rows["exterior"] = {"over":over,"peak":exterior.getextrema()[1]}
        if over>count*.01:
            issues.append([name,"exterior","pixels",over])
    print(key,len(steps),len(issues),issues[:3],flush=True)


jobs = [collect(theme,scale) for theme in ("light","dark") for scale in (1,2)]
results = matrix.run(source="examples/tooltips/src/App.rv")
for job in jobs:
    compare(results[job[0]],*job)
matrix.finish()
sys.exit(int(bool(issues)))
