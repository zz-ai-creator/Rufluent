"""Compare stable Fluent accordion states with the native Rust consumer."""
import hashlib
import json
from pathlib import Path
import ruvis_pin
import sys

from PIL import Image, ImageChops
from context_regions import visible_crop
from gallery_pixels import regions
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")
matrix = VisualMatrix("accordion")
root, reference, report = matrix.root, matrix.args.reference, matrix.report
issues = report["issues"]


def prepare(key, scale):
    meta = json.loads((reference / (key + ".json")).read_bytes())
    states = meta["states"]
    assert meta["version"] == "9.75.0" and len(states) == 13
    assert states[-1]["history"] == "History FF|TT|NNT|TN|N|WW|WW|D|."
    actions, indexes = [], []
    for i, state in enumerate(states):
        assert len(state["buttons"]) == len(state["ax"]) == 7
        assert [row["name"] for row in state["panels"]] == [
            b["name"]+" details" for b in state["buttons"] if b["expanded"]]
        for button, ax in zip(state["buttons"], state["ax"], strict=True):
            assert ax["name"] == button["name"] and ax["expanded"] == button["expanded"]
            assert all(ax.get(k, False) == button[k] for k in ("focused","disabled"))
        if "point" in state:
            actions.append({"clickAt": state["point"]})
        elif i:
            actions.append({"key": state["action"]})
        actions.append({"advanceMs": 300})
        actions.append({"assertVisible": state["history"]})
        for button in state["buttons"]:
            actions.append({"assertVisible" if button["expanded"] else "assertHidden": button["name"]+" details"})
        indexes.append(len(actions))
        actions.extend({"inspect": item["name"]} for item in state["buttons"] + state["panels"])
        actions.append({"screenshot": (root / f"{key}-{i}.png").as_posix()})
    matrix.add(key, key.split("-")[0], scale, actions, motion="reduce")
    return key, scale, actions, indexes, states


def compare(result, key, scale, actions, indexes, states):
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert len(steps) == len(actions) and all(step["ok"] for step in steps)
    for i, state in enumerate(states):
        sample = f"{key}-{i}"
        source = reference / (sample+".png")
        assert state["hashes"] == [hashlib.sha256(source.read_bytes()).hexdigest()] * 5
        web, native = [Image.open(p).convert("RGB") for p in (source, root / source.name)]
        assert web.size == native.size == (360*scale, 480*scale)
        r,g,b = ImageChops.difference(web,native).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        rows = report["cases"][sample] = []
        zones = matrix.regions(source, scale, reference / (key + ".json"), f"/states/{i}")
        zones.append(dict(name="viewport", box=[0, 0, 360, 480]))
        for j, row in enumerate(state["buttons"] + state["panels"]):
            step = steps[indexes[i]+j]
            name = row["name"]
            zones.append(dict(name=name, box=row["bounds"]))
            if "expanded" in row:
                sem = step["semantics"]
                assert sem["role"] == "Button" and sem["name"] == name
                for field in ("expanded","disabled","focused"):
                    if sem[field] != row[field]:
                        issues.append([sample,name,field,sem[field],row[field]])
            x,y,w,h = row["bounds"]
            box = step["layoutBounds"]
            a,c = box["x"],box["y"]
            error = max(abs(a-x),abs(c-y),abs(a+box["width"]-x-w),abs(c+box["height"]-y-h))
            if error > 1:
                issues.append([sample,name,"geometry",error])
            metrics = {"name":name,"maxEdge":error}
            if "icon" in row:
                left,top,width,height = row["icon"]
                zones.append(dict(name=name + ".arrow", box=row["icon"]))
                icon = visible_crop(diff, tuple(round(v*scale) for v in (left,top,left+width,top+height)))
                metrics["arrow"] = [sum(icon.histogram()[9:]),icon.getextrema()[1]]
                if metrics["arrow"][0] * 100 > icon.width * icon.height:
                    issues.append([sample, name, "arrow", metrics["arrow"][0]])
            rows.append(metrics)
            for pad in ([0,4] if row.get("focused") else [0]):
                crop = visible_crop(diff, tuple(round(v*scale) for v in (x-pad,y-pad,x+w+pad,y+h+pad)))
                over = sum(crop.histogram()[9:])
                field = "focus" if pad else "pixels"
                metrics[field] = [over,crop.getextrema()[1]]
                if over > crop.width*crop.height*.01:
                    issues.append([sample,name,field,over])
        areas = regions(dict(regions=zones, scale=scale), diff)
        report.setdefault("regions", {})[sample] = areas
        for area in areas:
            if area["flagged"]:
                issues.append([sample, area["name"], "context", area["over8"]])
    print(key,len(steps),len(issues),issues[:2],flush=True)


def check_lifecycle():
    scenario = Path("examples/accordion/lifecycle.json")
    source = Path("examples/accordion/src/Lifecycle.rv")
    trace = root / "lifecycle.trace.json"
    pin = trace.with_suffix(".pin.json")
    if matrix.args.recheck:
        ruvis_pin.check_record(pin, trace)
    else:
        proc = ruvis_pin.run_native(matrix.args.renderer, trace, [
            matrix.args.cli, "test", source, "--scenario", scenario, "--motion", "no-preference",
        ])
        assert proc.returncode == 0, proc.stderr[:400]
    matrix.files.extend([scenario, source, trace, pin])
    result = json.loads(trace.read_bytes())
    assert result["ok"], str(result["diagnostics"])[:400]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == len(json.loads(scenario.read_bytes())) == 30
    assert all(step["ok"] for step in result["steps"])
    report["lifecycleSteps"] = len(result["steps"])


check_lifecycle()
plans = [prepare(f"{theme}-{scale}", scale) for theme in ("light", "dark") for scale in (1, 2)]
results = matrix.run()
for plan in plans:
    compare(results[plan[0]], *plan)
matrix.finish()
sys.exit(int(bool(issues)))
