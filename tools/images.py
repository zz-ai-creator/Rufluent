"""Check the rendered images, event sequence, roles and resource recovery."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from visual_matrix import VisualMatrix
from helper_controls import compare_helpers, shot_trees

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("images")
root, reference, report = matrix.root, matrix.args.reference, matrix.report


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def prepare(theme, scale):
    key = f"{theme}-{scale}"
    actions = []
    fixture = json.loads(Path("examples/images/test.json").read_bytes())
    static = [act for act in fixture if "inspect" in act and act["inspect"]!="Preview"]
    assert len(static) == 12
    for action in fixture:
        if action in ({"assertVisible":"Events LE"},{"assertVisible":"Events LEL"}):
            actions.extend(static)
        actions.append(action)
        if action == {"inspect":"Preview"}:
            state = next(a["assertVisible"] for a in reversed(actions) if "assertVisible" in a).split()[1]
            actions.append({"tree": True})
            actions.append({"screenshot": (root / f"{key}-{state}.png").as_posix()})
    matrix.add(key, theme, scale, actions)
    return key, scale, actions


def compare(data, key, scale, actions):
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    trees = shot_trees(actions, data["steps"])
    entries = [s for s in data["steps"] if s["action"] == "inspect"]
    assert len(entries) == 39
    events = []
    for index, state in enumerate(("L","LE","LEL")):
        sample = f"{key}-{state}"
        meta = json.loads((reference / (sample + ".json")).read_bytes())
        source = reference / (sample + ".png")
        events.append("Events " + state)
        assert meta["events"] == events
        assert meta["native"] == [["load" if c=="L" else "error","preview",False,False] for c in state]
        assert meta["version"] == "9.75.0"
        assert meta["frames"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (448*scale,200*scale)
        diff = ImageChops.difference(web, native)
        diff.save(matrix.out / (sample + ".diff.png"))
        r,g,b = diff.split()
        delta = ImageChops.lighter(ImageChops.lighter(r,g),b)
        zones = matrix.regions(source, scale, source.with_suffix(".json"), "/frames")
        compare_helpers(report, source, meta, trees, scale, delta, zones)
        rows = report["cases"][sample] = []
        for row, step in zip(meta["rows"],entries[13*index:13*(index+1)],strict=True):
            sem = step["semantics"]
            assert sem["role"] == "Image" and sem["name"] == row["label"]
            assert not sem["focused"] and not sem["accessibilityHidden"]
            error = max(abs(a-b) for a,b in zip(edges(row),edges(step["layoutBounds"])))
            x,y,right,bottom = edges(row)
            region = tuple(round(n*scale) for n in (x-4,y-4,right+4,bottom+4))
            area = delta.crop(region)
            fraction = sum(area.histogram()[9:])/(area.width*area.height)
            # Avoid antialiased band boundaries when comparing the flat interiors.
            points, probes = [], []
            if row["loaded"]:
                for j in range(1,8):
                    for i in range(1,8):
                        px = int((x+row["width"]*i/8)*scale)
                        py = int((y+row["height"]*j/8)*scale)
                        patch = web.crop((px-1,py-1,px+2,py+2))
                        if all(lo==hi for lo,hi in patch.getextrema()):
                            points.append(delta.getpixel((px,py)))
                            probes.append([px / scale, py / scale])
                assert points
            peak = max(points,default=None)
            entry = dict(label=row["label"],edge=error,peak=area.getextrema()[1],exact=sum(area.histogram()[1:]),
                         flatPeak=peak,fraction=fraction)
            if not row["loaded"]:
                # Keep the full padded comparison below. Isolate the 16px
                # failure marker to distinguish glyph and layout regressions.
                assert row["label"] == "Preview" and state == "LE"
                symbol = tuple(round(n*scale) for n in (x, y, x+16, y+16))
                marker = delta.crop(symbol)
                outside = delta.crop(region)
                outside.paste(0, (symbol[0]-region[0], symbol[1]-region[1],
                                  symbol[2]-region[0], symbol[3]-region[1]))
                entry["markerOver8"] = sum(marker.histogram()[9:])
                entry["outsideMarkerOver8"] = sum(outside.histogram()[9:])
                entry["outsideMarkerPeak"] = outside.getextrema()[1]
            zones.append(dict(name=row["label"], box=[x, y, row["width"], row["height"]], probes=probes))
            rows.append(entry)
            if error>1 or fraction>0.01 or (peak is not None and peak>1):
                report["issues"].append([sample,entry])
    print(key,len(actions),len(report["issues"]),flush=True)


plans = []
for theme in ("light","dark"):
    for scale in (1,2):
        plans.append(prepare(theme, scale))
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
if report["issues"]:
    print(report["issues"][:3])
    sys.exit(1)
