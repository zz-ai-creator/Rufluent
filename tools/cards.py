"""Compare card groups and their actions with the pinned Fluent UI React reference."""
from context_regions import context_bounds
from gallery_pixels import regions
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--choice", action="store_true")
parser.add_argument("--adjacent-history", action="store_true",
                    help="Separately compare Choice with React's three adjacent history text nodes")
parser.add_argument("--separate-clicks", action="store_true",
                    help="Also model the reference's independent mouse.click calls in a separate run")
options, argv = parser.parse_known_args()
choice = options.choice
if options.separate_clicks and not choice:
    parser.error("--separate-clicks requires --choice")
prefix = "card-choice" if choice else "cards"
if options.separate_clicks:
    prefix += "-single"
if options.adjacent_history:
    if not choice:
        parser.error("--adjacent-history requires --choice")
    prefix += "-nodes"
matrix = VisualMatrix("cards", argv, prefix=prefix)
root, reference, report = matrix.root, matrix.args.reference, matrix.report
issues = report["issues"]


def choice_source():
    source = Path("examples/cards/src/Choice.rv")
    if not options.adjacent_history:
        return source.as_posix()
    # HTML comments delimit text nodes without introducing an inline element.
    template = source.read_bytes()
    reference_text = Path("tools/reference/card_choice.jsx").read_bytes()
    title = b"<span>History {{ history }}.</span>"
    if template.count(title) != 1 or reference_text.count(b'<span id="history">History {history}.</span>') != 1:
        raise ValueError("Expected one Choice history line in each source")
    content = template.replace(title, b"<span>History <!-- -->{{ history }}<!-- -->.</span>")
    target = source.parents[1] / "target/history" / sha256(content).hexdigest() / source.name
    if not target.exists() and not matrix.args.recheck:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    if target.read_bytes() != content:
        raise ValueError(f"Unexpected history fixture at {target}")
    return target.as_posix()


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    data = json.loads((reference/(key+".json")).read_bytes())
    states = data["states"]
    assert data["version"] == "9.75.0" and len(states) == (18 if choice else 14)
    assert states[-1]["history"] == ("History L1L0L0A0A0R1R1L1A1R1R1O." if choice else "History POSHRE.")
    actions,indexes = [],[]
    for i,s in enumerate(states):
        if "point" in s:
            if options.separate_clicks and i and "point" in states[i - 1]:
                # Playwright sends clickCount=1 for each mouse.click call. The
                # native input router groups nearby presses by simulated time.
                # Exceed both Windows' maximum (5000 ms) and the portable interval.
                actions.append({"advanceMs": 5001})
            actions.append({"clickAt":s["point"]})
        elif i:
            actions.append({"key":s["action"]})
        actions.append({"assertVisible":s["history"]})
        indexes.append(len(actions))
        if choice:
            assert len(s["cards"])==4 and len(s["buttons"])==2 and len(s["ax"])==10
            s["items"] = []
            for role,items in (("Group",s["cards"]),("Button",s["buttons"]),("Checkbox",s["cards"])):
                for item in items:
                    name = item["name"]
                    ax, = [a for a in s["ax"] if a["name"]==name and a["role"]==role.lower()]
                    s["items"].append(dict(item,role=role.lower(),focused=ax.get("focused",False),ax=ax))
                    actions.append({"inspect":{"label":name,"role":role}})
            s.update(text=[],preview=[],logo=[])
        assert len(s["items"]) == 10 and len(s["text"]) == (0 if choice else 5)
        actions.extend({"inspect":item["name"]} for item in s["items"] if not choice)
        actions.extend({"assertVisible":name} for name,_ in s["text"])
        actions.append({"screenshot":(root/f"{key}-{i}.png").as_posix()})
    matrix.add(key, theme, scale, actions, motion="reduce")
    return key, scale, states, actions, indexes


def compare(result, key, scale, states, actions, indexes):
    assert result["behavior"]=="rust" and not result["requiresVm"]
    steps = result["steps"]
    assert len(actions)==len(steps) and all(s["ok"] and s["action"] in a for s,a in zip(steps,actions,strict=True))
    for i,state in enumerate(states):
        sample = f"{key}-{i}"
        source = reference/(sample+".png")
        assert state["hashes"] == [digest(source)]*5
        web,native = [Image.open(p).convert("RGB") for p in (source, root/source.name)]
        assert web.size==native.size==(400*scale,(380 if choice else 620)*scale)
        r,g,b = ImageChops.difference(web,native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        rows = report["cases"][sample] = {}
        zones = matrix.regions(source, scale, reference/(key+".json"), f"/states/{i}")
        # In both pinned columns the last full-width child precedes the log
        # by the provider's 20px gap. The reference uses Body1 (20px line).
        anchor = "Done" if choice else "Nested"
        last, = [item for item in state["items"] if item["name"] == anchor]
        left, top, width, height = last["bounds"]
        bottom = top + height
        assert all(item["bounds"][1] + item["bounds"][3] <= bottom for item in state["items"])
        assert left == 20 and width == 360 and bottom + 40 <= web.height / scale
        history = dict(name="History", box=[left, bottom + 20, width, 20])
        zones.append(history)
        metric, = regions(dict(scale=scale, regions=[history]), diff)
        rows["History"] = metric
        if metric["flagged"]:
            issues.append([sample, "History", "pixels", metric["over8"]])
        over = sum(diff.histogram()[9:])
        rows["viewport"] = dict(over=over, peak=diff.getextrema()[1])
        if over * 100 > diff.width * diff.height:
            issues.append([sample, "viewport", "pixels", over])
        for j,item in enumerate(state["items"]):
            step = steps[indexes[i]+j]
            sem = step["semantics"]
            name = item["name"]
            assert sem["role"].lower()==item["role"] and sem["name"]==name and sem["focused"]==item["focused"], (sample,name,sem)
            if choice:
                ax = item["ax"]
                assert sem["disabled"]==ax.get("disabled",False), (sample,name,sem)
                if item["role"]=="checkbox":
                    assert sem["checked"]==(ax["checked"]=="true")==item["selected"], (sample,name,sem)
                    continue
            x,y,w,h = item["bounds"]
            zone = dict(name=name, box=[x,y,w,h])
            zones.append(zone)
            if choice and item["role"]=="group":
                zone["probes"] = [[x+w/2,y+h/2]]
                ink = diff.getpixel((round((x+w/2)*scale),round((y+h/2)*scale)))
                rows[name+"Fill"] = ink
                if ink>1:
                    issues.append([sample,name,"fill",ink])
            box = step["layoutBounds"]
            a,c = box["x"],box["y"]
            delta = max(abs(a-x),abs(c-y),abs(a+box["width"]-x-w),abs(c+box["height"]-y-h))
            if delta>1:
                issues.append([sample,name,"geometry",delta])
            for pad in ((8, 4) if item["role"] == "group" else (4,)):
                label = name + " +4px" if pad == 4 and item["role"] == "group" else name
                crop = diff.crop(context_bounds(diff.size, scale, (x, y, x+w, y+h), pad))
                over = sum(crop.histogram()[9:])
                rows[label] = {"maxEdge":delta,"over":over,"peak":crop.getextrema()[1]}
                if over > crop.width * crop.height * .01:
                    issues.append([sample,label,"pixels",over])
        if choice:
            continue
        assert len(state["preview"]) == 4 and len(state["logo"]) == 1
        for j,(x,y,w,h) in enumerate(state["preview"]+state["logo"]):
            ink = max(diff.getpixel((round(scale*a),round(scale*c))) for a,c in
                      [(x+2,y+h/2),(x+w-2,y+h/2),(x+w/2,y+2),(x+w/2,y+h-2),(x+w/2,y+h/2)])
            zones.append(dict(name=f"flat{j}",box=[x,y,w,h],probes=[
                [x+2,y+h/2],[x+w-2,y+h/2],[x+w/2,y+2],[x+w/2,y+h-2],[x+w/2,y+h/2]]))
            rows[f"flat{j}"] = ink
            if ink>1:
                issues.append([sample,j,"fill",ink])
    print(key,len(steps),len(issues),issues[:3],flush=True)


jobs = [prepare(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run(source=choice_source() if choice else None)
for job in jobs:
    compare(results[job[0]], *job)
matrix.finish()
sys.exit(int(bool(issues)))
