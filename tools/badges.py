"""Compare badge and divider geometry, text, edge strokes, fill and RGB coverage with React."""
import argparse
import json
from pathlib import Path
import sys
from visual_matrix import VisualMatrix, digest
from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--dividers", action="store_true")
options, argv = parser.parse_known_args()
dividers = options.dividers
example = "dividers" if dividers else "badges"
matrix = VisualMatrix(example, argv)
root, reference, report = matrix.root, matrix.args.reference, matrix.report
jobs = []


def edges(box):
    return box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"]


for key in ("light-1", "light-2", "dark-1", "dark-2"):
    theme, ratio = key.split("-")
    scale = int(ratio)
    browser = json.loads((reference / f"{key}.json").read_bytes())
    source = reference / f"{key}.png"
    assert browser["frames"] == [digest(source)] * 5
    assert browser["version"] == "9.75.0" and len(browser["rows"]) == (16 if dividers else 75)
    target = root / source.name
    actions = json.loads(Path(f"examples/{example}/test.json").read_bytes())
    if dividers:
        actions.extend({"inspect":{"label":row["label"],"role":"Separator"}}
                       for row in browser["rows"] if row["label"])
    else:
        actions.extend([{"key":"Tab"}, {"assertFocused":None}])
    actions.append({"screenshot":target.as_posix()})
    # Read the initial tree before keyboard navigation in the same host.
    matrix.add(key, theme, scale, [{"tree": True}, *actions])
    jobs.append((key, scale, browser, source, target, actions))

results = matrix.run()
for key, scale, browser, source, target, actions in jobs:
    data = results[key]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    initial, *steps = data["steps"]
    assert initial["ok"] and initial["action"] == "tree"
    assert all(s["ok"] and s["action"] in a for s, a in zip(steps, actions, strict=True))
    tree = initial["elements"]
    zones = matrix.regions(source, scale, reference / f"{key}.json", "/rows")
    if dividers:
        boxes = [e for e in tree if e["role"] == "Separator"]
        assert len(boxes) == 16
        assert len({e["labelledBy"] for e in boxes if e["labelledBy"]}) == 12
        for row, box in zip(browser["rows"],boxes,strict=True):
            assert row["orientation"] == box["orientation"]
            assert not box["focused"] and not box["accessibilityHidden"]
            assert bool(row["label"]) == bool(box["labelledBy"])
            if row["label"]:
                assert row["label"] == box["label"]
                assert sum(e["elementId"] == box["labelledBy"] for e in tree) == 1
            elif box["label"]:
                report["issues"].append([key, "anonymous separator", box["id"], box["label"]])
        icons = iter(())
    else:
        assert sum(e["type"] == "span" and e["accessibilityHidden"] for e in tree) == 16
        # The narrow boxes include roots, icon wrappers and decorative edge layers.
        boxes = [e for e in tree if e["type"] == "div" and e["layoutBounds"]["width"] < 488]
        strokes = [e for e in boxes if e["accessibilityHidden"]]
        assert all(not e["focused"] and not e["role"] for e in strokes)
        assert len(strokes) == 75, len(strokes)
        boxes = [e for e in boxes if not e["accessibilityHidden"]]
        # Each of the 16 icon samples contains one icon container.
        assert len(boxes) == 51 + 16*2 + 8, len(boxes)
        icons = iter(boxes[52:83:2])
        boxes = boxes[:51] + boxes[51:83:2] + boxes[83:]
        assert len(boxes) == 75, len(boxes)
        assert all(e["layoutBounds"] == b["layoutBounds"] for e,b in zip(strokes,boxes,strict=True))
        assert all(not e["focused"] and not e["role"] and not e["accessibilityHidden"] for e in boxes)
    steps = iter(s for s in steps if s["action"] == "inspect")
    web, native = [Image.open(p).convert("RGB") for p in (source, target)]
    assert web.size == native.size == ((512*scale,528*scale) if dividers else (520*scale,604*scale))
    diff = ImageChops.difference(web, native)
    diff.save(matrix.out / f"{key}-diff.png")
    r, g, b = diff.split()
    maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
    case = report["cases"][key] = {"exact":sum(maximum.histogram()[1:]), "rows":[]}
    outside = maximum.copy()
    for index, (row, box) in enumerate(zip(browser["rows"], boxes, strict=True)):
        label = row["label"]
        if "icon" in row:
            icon = next(icons)
            icon_error = max(abs(a-b) for a,b in zip(edges(row["icon"]),edges(icon["layoutBounds"])))
            if icon_error>1:
                report["issues"].append([key,index,"icon",icon_error])
        if label:
            step = next(steps)
            assert step["label"] == label and not step["semantics"]["focused"]
            for prop in ("fontSize","lineHeight","fontWeight"):
                expected = float(row[prop].removesuffix("px"))
                if step["style"][prop] != expected:
                    report["issues"].append([key,index,prop,step["style"][prop],expected])
        error = max(abs(a-b) for a,b in zip(edges(row), edges(box["layoutBounds"])))
        x,y,right,bottom = edges(row)
        region = tuple(round(n*scale) for n in (x-4,y-4,right+4,bottom+4))
        area = maximum.crop(region)
        outside.paste(0,region)
        fraction = sum(area.histogram()[9:]) / (area.width*area.height)
        l,t,w,h = [round(n*scale) for n in (x,y,right,bottom)]
        mid = (t+h)//2
        points = [(l,mid),(w-1,mid),((l+w)//2,t),((l+w)//2,h-1),(l+2*scale,mid)]
        zones.append(dict(name=f"{index+1} {label or example}", box=[x,y,right-x,bottom-y],
                          probes=[[a/scale,b/scale] for a,b in points]))
        peak = max(maximum.getpixel(p) for p in points)
        entry = dict(index=index,label=label,edge=error,flatPeak=peak,fraction=fraction,
                     peak=area.getextrema()[1],exact=sum(area.histogram()[1:]))
        case["rows"].append(entry)
        if error>1 or fraction>0.01 or peak>1:
            report["issues"].append([key,entry])
    assert next(steps,None) is None and next(icons,None) is None
    case["outside"] = sum(outside.histogram()[1:])
    if case["outside"]:
        report["issues"].append([key,"outside",case["outside"]])
    print(key, len(actions), max(r["edge"] for r in case["rows"]), case["exact"],len(report["issues"]),flush=True)
matrix.finish()
if report["issues"]:
    print(report["issues"][:2])
    sys.exit(1)
