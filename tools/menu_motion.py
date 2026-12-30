"""Compare menu or popover entrance and replay with paused Fluent animation frames."""
import hashlib
import json
import math
from pathlib import Path
import sys
from gallery_pixels import check_viewport
from menu_matrix import capture, capture_folder, capture_options, scenario_file

from PIL import Image, ImageChops

args, source = capture_options(sys.argv)
if not __debug__:
    raise RuntimeError("Assertions required")
edges = args[4:] == ["--popover-edges"]
popover = edges or args[4:] == ["--popover"]
assert popover or len(args)==4
stages = ("above", "below", "reopen") if popover else ("root", "child", "reopen")
entry = ["rufluent-popovers"] if popover else ["rufluent-menus", "examples/menus/src/Nested.rv"]
cli, renderer, reference = map(Path, args[1:4])
if edges:
    stages = ("Details", "Status", "Share", "Options", "reopen")
    entry.append("examples/popovers/src/Edges.rv")
folder, out = capture_folder(source, "popover-edge-motion" if edges else "popover-motion" if popover else "menu-motion")
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}


def check_edge_motion(states, times):
    for i, stage in enumerate(stages):
        label = "Options" if stage == "reopen" else stage
        keys = ["Tab", "Enter"] if not i else ["Escape", "Enter"] if stage == "reopen" else ["Escape", "Tab", "Enter"]
        samples = [s for s in states if s["stage"] == stage]
        end = samples[-1]["metrics"]
        for sample, t in zip(samples, times, strict=True):
            m = sample["metrics"]
            assert sample["keys"] == keys and m["label"] == label + " panel"
            assert m["focus"] == "Review"
            assert m["placement"] == ("bottom", "top-start", "left-start", "left-start", "left-start")[i]
            assert len(sample["timing"]) == 2
            for timing in sample["timing"]:
                assert timing["duration"] == times[-1]
                assert timing["easing"].replace(" ", "") == "cubic-bezier(0,0,0,1)"
            # The opacity and 10px slide share the same easing curve.
            u = (t / times[-1]) ** (1/3)
            remaining = (1 - u) ** 2 * (1 + 2*u)
            assert abs(1 - m["opacity"] - remaining) < .001
            dx, dy = ((0, -10), (0, 10), (10, 0), (10, 0), (10, 0))[i]
            for j, (key, distance) in enumerate((("x", dx), ("y", dy))):
                assert abs(m[key] - end[key] - distance * remaining) < .01
                assert abs(m["arrow"][j] - end["arrow"][j] - distance * remaining) < .01
                assert abs(m["arrow"][2+j] - (12 if i == 1 else 16)) < .1


def plan(theme, scale, motion):
    key = f"{theme}-{scale}-{motion}"
    web = json.loads((reference / f"{key}.json").read_bytes())
    assert web["version"] == "9.75.0"
    states = web["states"]
    times = [0, 1] if motion == "reduce" else [0, 50, 100, 200, 300, 400]
    assert [(s["stage"], s["ms"]) for s in states] == [
        (stage, t) for stage in stages for t in times]
    if edges:
        check_edge_motion(states, times)
    actions, offsets = [], []
    for s in states:
        stage, ms = s["stage"], s["ms"]
        shot = f"{key}-{stage}-{ms}.png"
        assert s["frames"] == [hashlib.sha256((reference / shot).read_bytes()).hexdigest()] * 5
        if not ms:
            actions.extend({"key": k} for k in s["keys"])
        else:
            actions.append({"advanceMs": ms - previous})
        previous = ms
        actions.append({"assertFocused": s["metrics"]["focus"]})
        offsets.append((len(actions), shot))
        if edges:
            label = s["metrics"]["label"]
        elif popover:
            label = "Details panel" if stage=="above" else "Status panel"
        else:
            label = {"role": "Menu", "label": "Actions" if stage=="root" else "Share"}
        actions.append({"inspect": label})
        actions.append({"screenshot": (folder / shot).as_posix()})
    scenario = scenario_file(folder, out, key, actions)
    job = dict(id=key, theme=theme, scale=scale, motion=motion, scenario=scenario)
    return job, states, offsets


def compare(job, states, offsets, steps):
    key, scale = job["id"], job["scale"]
    report_steps = len(steps)
    case = report["cases"][key] = {"steps": report_steps, "frames": {}, "viewport": {}}
    for s, (index, shot) in zip(states, offsets, strict=True):
        box = steps[index]["bounds"]
        m = s["metrics"]
        # MenuList is inset from the animated panel by a 1px border and 4px padding.
        x, y, w, h = (m[k] for k in ("x", "y", "width", "height"))
        # bounds is an enclosing device-pixel rectangle, unlike layoutBounds.
        observed = (box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"])
        inset = 0 if popover else 5
        projected = (math.floor((x+inset)*scale), math.floor((y+inset)*scale),
                     math.ceil((x+w-inset)*scale), math.ceil((y+h-inset)*scale))
        edge = max(abs(a*scale-b) for a,b in zip(observed, projected, strict=True))
        actual, expected = [Image.open(p / shot).convert("RGB") for p in (folder, reference)]
        assert actual.size == expected.size == ((600*scale,400*scale) if popover else (400*scale,320*scale))
        r, g, b = ImageChops.difference(actual, expected).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        case["viewport"][shot] = check_viewport(diff, report["issues"], shot)
        crop = diff.crop(tuple(round(v*scale) for v in (x-4,y-4,x+w+4,y+h+4)))
        count = sum(crop.histogram()[9:])
        flat = diff.getpixel((round((x+w-8)*scale),round((y+h-9)*scale)))
        case["frames"][shot] = [edge, count, crop.getextrema()[1], flat]
        if edge != 0 or count > crop.width*crop.height*.01 or flat > 1:
            report["issues"].append([shot,edge,count,flat])
        if edges:
            ax, ay, aw, ah = m["arrow"]
            for pad in (2, 4):
                arrow = diff.crop(tuple(round(v*scale) for v in (ax-pad, ay-pad, ax+aw+pad, ay+ah+pad)))
                pixels = sum(arrow.histogram()[9:])
                case.setdefault("arrows", {}).setdefault(shot, {})[str(pad)] = [
                    pixels, arrow.width * arrow.height, arrow.getextrema()[1]]
                if pixels > arrow.width*arrow.height*.01:
                    report["issues"].append([shot, "arrow", pad, pixels])
    (out / "report.json").write_text(json.dumps(report,indent=2))
    print(key, report_steps, len(report["issues"]), flush=True)


plans = [plan(theme, scale, motion)
         for theme in ("light", "dark") for scale in (1, 2) for motion in ("no-preference", "reduce")]
jobs = [plan_row[0] for plan_row in plans]
results = capture(cli, renderer, entry, jobs, folder, out)
for job, states, offsets in plans:
    compare(job, states, offsets, results[job["id"]])
sys.exit(int(bool(report["issues"])))
