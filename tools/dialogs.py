"""Replay modal dialog focus, request order, identity and settled paint."""
import hashlib
import json
from pathlib import Path
import sys
from menu_matrix import capture, capture_folder, capture_options, scenario_file
from PIL import Image, ImageChops, ImageDraw

if "--legacy" in sys.argv:
    raise SystemExit("Unpinned overlay recordings are archived.")
args, source = capture_options(sys.argv)
if not __debug__:
    raise RuntimeError("Assertions required")
variants = {
    "": ("dialogs", None),
    "--title-action": ("dialog-title", "TitleAction"),
    "--actions": ("dialog-split", "Actions"),
    "--fluid": ("dialog-fluid", "Fluid"),
    "--scroll": ("dialog-scroll", "Long"),
    "--resize": ("dialog-resize", None),
    "--rtl-resize": ("dialog-rtl-resize", "ResizeRtl"),
    "--alert": ("alerts", "Alert"),
}
assert len(args) in (4,5)
mode = args[4] if len(args) == 5 else ""
prefix, component = variants[mode]
title_action = mode == "--title-action"
scroll = mode == "--scroll"
resize = mode in ("--resize","--rtl-resize","--actions","--fluid")
alert = mode == "--alert"
role_name = "alertdialog" if alert else "dialog"
entry = [f"examples/dialogs/src/{component}.rv"] if component else []
cli, renderer, reference = map(Path,args[1:4])
Path("target/rust").mkdir(parents=True, exist_ok=True)
folder, out = capture_folder(source, prefix)
cli_hash = hashlib.sha256(cli.read_bytes()).hexdigest()
report = {"cli": cli_hash, "cases": {}, "issues": []}
issues = report["issues"]


def plan(theme, scale, viewport=520):
    key = f"{theme}-{scale}" + (f"-{viewport}" if scroll else "")
    data = json.loads((reference/(key+".json")).read_bytes())
    states = data["states"]
    assert data["version"]=="9.75.0" and len(states)==(7 if scroll else 10 if resize else 16 if alert else 14)
    if title_action:
        assert [s["focus"] for s in states[2:6]] == ["Close","Cancel","Save","Cancel"]
        assert states[8]["changes"][-1] == ["triggerClick",False]
    if alert:
        assert states[12]["action"]=="outside" and states[12]["changes"]==states[11]["changes"]
        assert states[12]["focus"] is None and states[13]["focus"]=="Cancel"
        assert states[14]["changes"][-1]==["escapeKeyDown",False]
    for i,state in enumerate(states):
        visible = (i < 6) if scroll else resize or i in (2,3,4,5,7,9,11) or (alert and i in (12,13))
        if title_action and visible:
            assert [item["name"] for item in state["items"] if item["tag"]=="h2"]==["Save changes?"]
            assert sum(item["tag"]=="button" and item["name"]=="Close" for item in state["items"])==1
        assert sum(item["role"]==role_name for item in state["items"])==int(visible)
    steps, indices = [], []
    if scroll:
        assert [s["action"] for s in states] == ["open",100,900,-1000,"Tab","Shift+Tab","Escape"]
        assert [s["items"][5 if viewport==520 else 2]["scroll"][0] for s in states[:6]] == (
            [0,100,180,0,0,0] if viewport==520 else [388,388,388,0,388,388])
        steps.extend([{"setViewport":{"width":800,"height":viewport,"scale":scale}},{"key":"Tab"},{"key":"Enter"}])
    if resize:
        assert [state["action"] for state in states] == [
            [800,520],[600,520],[481,520],[480,520],[375,520],[240,520],
            [480,360],[480,359],[600,359],[800,520]]
        if mode == "--rtl-resize":
            for state in states:
                short = state["action"][1] <= 359
                assert state["surface"] == {
                    "dir": "rtl",
                    "padding": ["20px" if short else "24px", "24px"],
                    "borders": ["4px" if short else "1px", "1px"],
                }
        assert all(state["changes"] == [["triggerClick",True]] and state["focus"]==("Help" if mode=="--actions" else "Cancel") for state in states)
        assert all(sum(item["part"]=="fui-DialogActions" for item in state["items"]) ==
                   (2 if mode=="--actions" else 1) for state in states)
        steps.extend([{"key":"Tab"},{"key":"Enter"}])
    for i,state in enumerate(states):
        if scroll and isinstance(state["action"],int):
            steps.append({"wheel":{"at":[400,viewport//2],"deltaY":state["action"]}})
        elif resize:
            width,height = state["action"]
            steps.append({"setViewport":{"width":width,"height":height,"scale":scale}})
        elif "point" in state:
            steps.append({"clickAt":state["point"]})
        elif i:
            steps.append({"key":state["action"]})
        log = "".join({("triggerClick",True):"O",("triggerClick",False):"C",
                       ("escapeKeyDown",False):"E",("backdropClick",False):"B"}[tuple(change)]
                      for change in state["changes"])
        steps.extend([{"advanceMs":500},{"assertFocused":state["focus"]},{"assertVisible":f"Log {log}."}])
        indices.append({})
        for j,item in enumerate(state["items"]):
            role = {"button":"Button","h2":"Heading"}.get(item["tag"])
            if item["role"]==role_name:
                assert item["modal"]=="true" and item["name"]=="Save changes?"
                role = "AlertDialog" if alert else "Dialog"
            if role:
                indices[i][j] = len(steps)
                steps.append({"inspect":{"label":item["name"],"role":role}})
        if len(state["items"])==2:
            steps.append({"assertHidden":"Cancel"})
        steps.append({"screenshot":(folder/f"{key}-{i}.png").as_posix()})
    scenario = scenario_file(folder, out, key, steps)
    job = dict(id=key, theme=theme, scale=scale, scenario=scenario, motion="reduce")
    return job, (key, scale, states, indices, viewport)


def compare(steps, key, scale, states, indices, viewport):
    for i,state in enumerate(states):
        name = f"{key}-{i}"
        src = reference/(name+".png")
        assert state["hashes"]==[hashlib.sha256(src.read_bytes()).hexdigest()]*5
        web,native = [Image.open(path).convert("RGB") for path in (src,folder/src.name)]
        width,height = state["action"] if resize else (800,viewport)
        assert web.size==native.size==(width*scale,height*scale)
        r,g,b = ImageChops.difference(web,native).split()
        diff = ImageChops.lighter(r,ImageChops.lighter(g,b))
        rows = report["cases"][name] = {}
        mask = Image.new("L",web.size,255)
        title_id = None
        for j,item in enumerate(state["items"]):
            label = item["name"] if item["tag"]=="button" else item["part"]
            if label == "fui-DialogActions" and mode == "--actions":
                label += "-" + item["name"]
            if label in rows or label == "exterior":
                raise ValueError(f"Duplicate dialog region in {name}: {label}")
            x,y,w,h = item["bounds"]
            delta = None
            if j in indices[i]:
                step = steps[indices[i][j]]
                sem = step["semantics"]
                assert sem["name"]==item["name"]
                if item["role"]==role_name:
                    title_id = sem["labelledBy"]
                    assert sem["ariaModal"] and title_id
                elif item["tag"]=="h2":
                    assert sem["level"]==2 and sem["elementId"]==title_id
                box = step["layoutBounds"]
                a,c = box["x"],box["y"]
                delta = max(abs(a-x),abs(c-y),abs(a+box["width"]-x-w),abs(c+box["height"]-y-h))
                if delta>1:
                    issues.append([name,label,"geometry",delta])
            rect = tuple(round(v*scale) for v in (x,y,x+w,y+h))
            if scroll:
                rect = (max(0,rect[0]), max(0,rect[1]), min(web.width,rect[2]), min(web.height,rect[3]))
                if rect[3] <= rect[1]:
                    rows[label] = {"maxEdge":delta,"offscreen":True}
                    continue
            left,top,right,bottom = rect
            ImageDraw.Draw(mask).rectangle((left,top,right-1,bottom-1),fill=0)
            crop = diff.crop(rect)
            over = sum(crop.histogram()[9:])
            rows[label] = {"maxEdge":delta,"over":over,"peak":crop.getextrema()[1]}
            if over>crop.width*crop.height*.01:
                issues.append([name,label,"pixels",over])
            # Keep the original crop and check the visible focus margin independently.
            margin = 4 * scale
            padded = diff.crop((max(0, left-margin), max(0, top-margin),
                                min(diff.width, right+margin), min(diff.height, bottom+margin)))
            rows[label]["paddedOver"] = count = sum(padded.histogram()[9:])
            rows[label]["paddedPeak"] = padded.getextrema()[1]
            if count*100 > padded.width*padded.height:
                issues.append([name, label, "padded pixels", count])
        exterior = ImageChops.multiply(mask,diff)
        over = sum(exterior.histogram()[9:])
        rows["exterior"] = {"over":over,"peak":exterior.getextrema()[1]}
        if over>mask.histogram()[255]*.01:
            issues.append([name,"exterior","pixels",over])
        if diff.getpixel((8*scale,8*scale))>1:
            issues.append([name,"backdrop","sample",diff.getpixel((8*scale,8*scale))])
    if scroll:
        moved, restored = (2,3) if viewport == 520 else (3,5)
        for root in (reference,folder):
            images = []
            for index in (0,moved,restored):
                with Image.open(root/f"{key}-{index}.png") as image:
                    images.append(image.convert("RGB"))
            changed = ImageChops.difference(images[0],images[1]).getbbox()
            if not changed or images[0].tobytes()!=images[2].tobytes():
                issues.append([key,root.name,"scroll and restore"])
            if viewport == 520 and changed:
                x,y,w,h = states[0]["items"][5]["bounds"]
                if not (x*scale <= changed[0] and y*scale <= changed[1]
                        and changed[2] <= (x+w)*scale and changed[3] <= (y+h)*scale):
                    issues.append([key,root.name,"scroll outside content",changed])
    if resize:
        for root in (reference,folder):
            with Image.open(root/f"{key}-0.png") as before, Image.open(root/f"{key}-9.png") as after:
                if before.convert("RGB").tobytes()!=after.convert("RGB").tobytes():
                    issues.append([key,root.name,"restore"])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,len(steps),len(issues),issues[:3],flush=True)


def check_mode_changes():
    scenario = Path("examples/dialogs/modes.json")
    job = dict(id="modes", scenario=str(scenario), theme="light", scale=1, motion="reduce")
    fixture = ["rufluent-dialogs", "examples/dialogs/src/Modes.rv"]
    steps = capture(cli, renderer, fixture, [job], folder, out, "-modes")["modes"]
    assert len(steps) == len(json.loads(scenario.read_bytes())) == 17
    assert all(step["ok"] for step in steps)
    nodes = [step["semantics"] for step in steps if step.get("semantics")]
    assert [node["role"] for node in nodes] == ["Dialog","Heading","AlertDialog","Heading","Dialog","Heading"]
    title = nodes[0]["labelledBy"]
    assert title and all(node["name"] == "Outer" for node in nodes)
    assert all(node["ariaModal"] and node["labelledBy"] == title for node in nodes[::2])
    assert all(node["level"] == 2 and node["elementId"] == title for node in nodes[1::2])
    print("role changes", len(steps), flush=True)


if alert:
    check_mode_changes()
plans = [plan(theme, scale, viewport)
         for theme in ("light", "dark") for scale in (1, 2) for viewport in ([520, 320] if scroll else [520])]
fixture = ["rufluent-dialogs", *entry]
jobs = [job for job, _ in plans]
results = capture(cli, renderer, fixture, jobs, folder, out)
for job, inputs in plans:
    compare(results[job["id"]], *inputs)
sys.exit(int(bool(issues)))
