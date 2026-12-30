"""Compare settled popover focus, activation, layout, controls and shadow with Chrome."""
import hashlib
import json
from pathlib import Path
import sys
from menu_matrix import capture, capture_folder, capture_options, scenario_file
from context_regions import add_context_margin, frame_regions, visible_crop
from PIL import Image, ImageChops, ImageDraw

if "--legacy" in sys.argv:
    raise SystemExit("Unpinned overlay recordings are archived.")
args, source = capture_options(sys.argv)
if not __debug__:
    raise RuntimeError("Assertions required")
resize_motion = args[4:] == ["--resize-motion"]
resize = resize_motion or args[4:] == ["--resize"]
scroll = args[4:] == ["--scroll"]
edges = resize or scroll or args[4:] == ["--edges"]
arrows = edges or args[4:] == ["--arrows"]
context = args[4:] == ["--position-context"]
assert arrows or context or len(args)==4
cli, renderer, reference = map(Path,args[1:4])
prefix = args[4][2:] if context else "popovers"
if arrows:
    prefix = "popover-" + args[4][2:]
folder, out = capture_folder(source, prefix)
cli_hash = hashlib.sha256(cli.read_bytes()).hexdigest()
report = {"cli": cli_hash, "cases": {}, "issues": []}
issues = report["issues"]


def validate_edges(states):
    labels = ["Details", "Status", "Share", "Options"]
    assert [s["action"] for s in states] == ["rest"] + ["Tab", "Enter", "Escape"] * 4
    for i, state in enumerate(states):
        items = state["items"]
        assert [v["name"] for v in items[:4]] == labels
        focused = [v["name"] for v in items if v["focused"]]
        opened = state["action"] == "Enter"
        index = (i - 1) // 3
        assert focused == ([] if i == 0 else ["Review" if opened else labels[index]])
        assert len(items) == (6 if opened else 4)
        assert [v["expanded"] for v in items[:4]] == [str(opened and j == index).lower() for j in range(4)]
        if not opened:
            assert "arrow" not in state
            continue
        assert state["placement"] == ("bottom", "top-start", "left-start", "left-start")[index]
        assert items[4]["name"] == labels[index] + " panel" and items[4]["role"] == "group"
        x, y, w, h = items[4]["bounds"]
        l, t, u, v = items[index]["bounds"]
        ax, ay, aw, ah = state["arrow"]["bounds"]
        depth = 6 if index == 1 else 8
        assert abs(aw - depth*2) < .1 and abs(ah - depth*2) < .1
        if index == 0:
            assert y == t + v + depth
            center = l + u/2, y + 1
        elif index == 1:
            assert y + h + depth == t and x + w == l + u
            center = l + u/2, y + h - 1
        else:
            assert x + w + depth == l and y == t
            center = x + w - 1, t + v/2
        assert max(abs(ax + aw/2 - center[0]), abs(ay + ah/2 - center[1])) <= .5


def validate_resize(states):
    labels = ["Details", "Status", "Share", "Options"]
    assert [s["action"] for s in states] == [
        "rest", "Tab", "Tab", "Tab", "Tab", "Enter", 800, 760, 600, 800, 600, "Escape", 800, "Enter", "Escape"]
    width = 600
    opened_count = 0
    for i, state in enumerate(states):
        if state["action"] == "Enter":
            opened_count += 1
        if resize_motion:
            assert state["entrances"] == [400, 400] * opened_count
        else:
            assert "entrances" not in state
        if type(state["action"]) is int:
            width = state["action"]
        assert state["width"] == width
        items = state["items"]
        opened = 5 <= i <= 10 or i == 13
        assert [v["name"] for v in items[:4]] == labels and len(items) == (6 if opened else 4)
        expected = "Review" if opened else labels[min(i, 4)-1]
        assert [v["name"] for v in items if v["focused"]] == ([expected] if i else [])
        assert [v["expanded"] for v in items[:4]] == ["false"]*3 + [str(opened).lower()]
        if not opened:
            assert "arrow" not in state
            continue
        assert items[4]["name"] == "Options panel" and items[4]["role"] == "group"
        left = width == 600
        assert state["placement"] == ("left-start" if left else "right-start")
        x, y, w, _ = items[4]["bounds"]
        l, t, u, v = items[3]["bounds"]
        assert y == t and (l-x-w if left else x-l-u) == 8
        ax, ay, aw, ah = state["arrow"]["bounds"]
        assert abs(aw-16) < .1 and abs(ah-16) < .1
        assert abs(ax+aw/2 - (x+w-1 if left else x+1)) <= .5 and abs(ay+ah/2-t-v/2) <= .5


def validate_scroll(states):
    labels = ["Details", "Status"]
    assert [s["action"] for s in states] == [
        "rest", "Tab", "Enter", [0, 80], [0, 96], [1, 120], [1, -120], [0, -96], [0, -80], "Escape",
        "Tab", "Enter", [1, 120], [1, 144], [0, 80], [0, -80], [1, -144], [1, -120], "Escape"]
    offset = [0, 0]
    for i, state in enumerate(states):
        if isinstance(state["action"], list):
            pane, delta = state["action"]
            offset[pane] += delta
        assert state["scrollTop"] == offset
        items = state["items"]
        active = 0 if i < 10 else 1
        opened = 2 <= i <= 8 or 11 <= i <= 17
        assert [v["name"] for v in items[:2]] == labels and len(items) == (4 if opened else 2)
        assert [v["expanded"] for v in items[:2]] == [str(opened and j == active).lower() for j in range(2)]
        expected = "Review" if opened else labels[active]
        assert [v["name"] for v in items if v["focused"]] == ([expected] if i else [])
        assert [v["bounds"][1] for v in items[:2]] == [200-offset[0], 320-offset[1]]
        if not opened:
            assert "arrow" not in state
            continue
        assert items[2]["role"] == "group" and items[2]["name"] == labels[active] + " panel"
        above = i in (2, 3, 7, 8, 11, 17)
        assert state["placement"] == ("top" if above else "bottom") + ("-start" if active else "")
        x, y, w, h = items[2]["bounds"]
        l, t, u, v = items[active]["bounds"]
        depth = 6 if active else 8
        assert (t-y-h if above else y-t-v) == depth
        assert (x+w == l+u if active else x+w/2 == l+u/2)
        ax, ay, aw, ah = state["arrow"]["bounds"]
        assert abs(aw-2*depth) < .1 and abs(ah-2*depth) < .1
        assert abs(ax+aw/2-l-u/2) <= .5 and abs(ay+ah/2 - (y+h-1 if above else y+1)) <= .5


def plan(theme, scale):
    key = f"{theme}-{scale}"
    data = json.loads((reference/(key+".json")).read_bytes())
    states = data["states"]
    assert data["version"]=="9.75.0" and len(states)==(19 if scroll else 15 if resize else 13)
    if scroll:
        validate_scroll(states)
    elif resize:
        validate_resize(states)
    elif edges:
        validate_edges(states)
    else:
        assert states[-1]["history"]=="History RKAA."
    steps,index = [],[]
    for i,state in enumerate(states):
        if scroll and isinstance(state["action"], list):
            pane, dy = state["action"]
            steps.append({"wheel": {"at": [24+300*pane, 160], "deltaY": dy}})
        elif resize and type(state["action"]) is int:
            steps.append({"setViewport": {"width": state["width"], "height": 400, "scale": scale}})
        elif "point" in state:
            steps.append({"clickAt":state["point"]})
        elif i:
            steps.append({"key":state["action"]})
        elapsed = 0
        if resize_motion and type(state["action"]) is int and "arrow" in state:
            for ms in (0, 100):
                if ms:
                    steps.append({"advanceMs": ms})
                steps.append({"assertFocused": "Review"})
                steps.append({"screenshot": (folder/f"{key}-{i}-at-{ms}.png").as_posix()})
                elapsed = ms
        steps.append({"advanceMs":500-elapsed})
        if not edges:
            steps.append({"assertVisible":state["history"]})
        if len(state["items"])==(2 if scroll else 4):
            steps.append({"assertHidden":"Review"})
        index.append(len(steps))
        steps.extend({"inspect":item["name"]} for item in state["items"])
        steps.append({"screenshot":(folder/f"{key}-{i}.png").as_posix()})
    scenario = scenario_file(folder, out, key, steps)
    job = dict(id=key, theme=theme, scale=scale, scenario=scenario,
               motion="no-preference" if resize_motion else "reduce")
    return job, (key, scale, states, index)


def compare(steps, key, scale, states, index):
    for i,state in enumerate(states):
        name = f"{key}-{i}"
        src = reference/(name+".png")
        assert state["hashes"]==[hashlib.sha256(src.read_bytes()).hexdigest()]*5
        web,native = [Image.open(path).convert("RGB") for path in (src,folder/src.name)]
        width = state["width"] if resize else 600
        assert web.size==native.size==(width*scale,400*scale)
        if resize_motion and type(state["action"]) is int and "arrow" in state:
            for ms in (0, 100):
                earlier = Image.open(folder/f"{name}-at-{ms}.png").convert("RGB")
                change = ImageChops.difference(earlier, native).getbbox()
                if change is not None:
                    issues.append([name, "changed after resize", ms, list(change)])
        r,g,b = ImageChops.difference(web,native).split()
        diff = ImageChops.lighter(r,ImageChops.lighter(g,b))
        rows = report["cases"][name] = {}
        regions = frame_regions(out, src.name, diff)
        panel = None
        mask = Image.new("L",web.size,255)
        for j,item in enumerate(state["items"]):
            step = steps[index[i]+j]
            sem = step["semantics"]
            label = item["name"]
            assert sem["name"]==label and sem["role"].lower()==item["role"],(name,item,sem)
            assert sem["focused"]==item["focused"] and sem["disabled"]==item["disabled"],(name,label,sem)
            if item["expanded"] is not None:
                assert sem["expanded"] is (item["expanded"]=="true") and not sem.get("hasPopup"),(name,label,sem)
            x,y,w,h = item["bounds"]
            box = step["bounds" if scroll else "layoutBounds"]
            a,c = box["x"],box["y"]
            delta = max(abs(a-x),abs(c-y),abs(a+box["width"]-x-w),abs(c+box["height"]-y-h))
            if delta>1:
                issues.append([name,label,"geometry",delta])
            rect = tuple(round(v*scale) for v in (x,y,x+w,y+h))
            left,top,right,bottom = rect
            ImageDraw.Draw(mask).rectangle((left,top,right-1,bottom-1),fill=0)
            add_context_margin(regions, label, scale, (x,y,x+w,y+h))
            crop = visible_crop(diff, rect)
            over = sum(crop.histogram()[9:])
            rows[label] = {"maxEdge":delta,"over":over,"peak":crop.getextrema()[1]}
            if over>crop.width*crop.height*.01:
                issues.append([name,label,"pixels",over])
            if item["role"]=="group":
                panel = rect
                ink = max(diff.getpixel((round(u*scale),round(v*scale))) for u,v in
                          [(x+5,y+h/2),(x+w-5,y+h/2),(x+w/2,y+5),(x+w/2,y+h-5)])
                rows[label]["fill"] = ink
                if ink>1:
                    issues.append([name,label,"fill",ink])
        assert ("arrow" in state)==(arrows and panel is not None)
        if panel and arrows:
            x,y,w,h = state["arrow"]["bounds"]
            assert 11 < w < 17 and abs(w-h)<.01
            region = tuple(round(v*scale) for v in (x-2,y-2,x+w+2,y+h+2))
            add_context_margin(regions, "arrow", scale, (x,y,x+w,y+h))
            crop = visible_crop(diff, region)
            over = sum(crop.histogram()[9:])
            rows["arrow"] = {"over":over,"peak":crop.getextrema()[1]}
            if over > .01*crop.width*crop.height:
                issues.append([name,"arrow","pixels",over])
        for tag, crop in regions.items():
            hist = crop.histogram()
            over = sum(hist[9:])
            total = crop.width * crop.height
            assert tag not in rows
            rows[tag] = dict(exact=sum(hist[1:]), total=total, over=over, peak=crop.getextrema()[1])
            if over > total * .01:
                issues.append([name, tag, "pixels", over])
        if panel:
            l,t,r,b = panel
            pad = 48*scale
            region = (max(0,l-pad),max(0,t-pad),min(web.width,r+pad),min(web.height,b+pad))
            hist = diff.crop(region).histogram(mask.crop(region))
            count,over = sum(hist),sum(hist[9:])
            assert count>0
            rows["shadow"] = {"count":count,"over":over,"peak":max(i for i,n in enumerate(hist) if n)}
            if over>count*.01:
                issues.append([name,"shadow","pixels",over])
    if resize or scroll:
        # Contrast alone can hide a stale arrow on the wrong side of a dark surface.
        pairs = ((2, 8), (3, 7), (4, 6), (11, 17), (12, 16), (13, 15)) if scroll else ((5, 8), (5, 10), (6, 9), (6, 13))
        for first, later in pairs:
            pair = (f"{key}-{first}.png", f"{key}-{later}.png")
            for directory in (reference, folder):
                a, b = [Image.open(directory / file).convert("RGB") for file in pair]
                change = ImageChops.difference(a, b).getbbox()
                if directory == reference:
                    assert change is None, pair
                elif change is not None:
                    issues.append([key, "scroll return" if scroll else "resize return", first, later, list(change)])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,len(steps),len(issues),issues[:3],flush=True)


entry = ["examples/popovers/src/Edges.rv"] if edges else ["examples/popovers/src/Arrows.rv"] if arrows else ["examples/popovers/src/Position.rv"] if context else []
if scroll:
    entry = ["examples/popovers/src/Scroll.rv"]
plans = [plan(theme, scale)
         for theme in ("light", "dark") for scale in (1, 2)]
fixture = ["rufluent-popovers", *entry]
jobs = [job for job, _ in plans]
results = capture(cli, renderer, fixture, jobs, folder, out)
for job, inputs in plans:
    compare(results[job["id"]], *inputs)
sys.exit(int(bool(issues)))
