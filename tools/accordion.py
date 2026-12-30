"""Compare stable Fluent accordion states with the native Rust consumer."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="accordion-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
issues = report["issues"]


def compare(key, scale):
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
    scenario = root / (key+".json")
    scenario.write_text(json.dumps(actions))
    proc = subprocess.run([cli, "test", "-p", "rufluent-accordion", "--scenario", scenario,
                           "--engine", "native", "--ruvis-path", renderer, "--theme", key.split("-")[0],
                           "--scale", str(scale), "--motion", "reduce", "--json"], capture_output=True)
    (root / (key+".trace.json")).write_bytes(proc.stdout)
    result = json.loads(proc.stdout)
    assert proc.returncode == 0 and result["ok"], str(result["diagnostics"])[:400]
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
        for j, row in enumerate(state["buttons"] + state["panels"]):
            step = steps[indexes[i]+j]
            name = row["name"]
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
                icon = diff.crop(tuple(round(v*scale) for v in (left,top,left+width,top+height)))
                metrics["arrow"] = [sum(icon.histogram()[9:]),icon.getextrema()[1]]
            rows.append(metrics)
            for pad in ([0,4] if row.get("focused") else [0]):
                crop = diff.crop(tuple(round(v*scale) for v in (x-pad,y-pad,x+w+pad,y+h+pad)))
                over = sum(crop.histogram()[9:])
                field = "focus" if pad else "pixels"
                metrics[field] = [over,crop.getextrema()[1]]
                if over > crop.width*crop.height*.01:
                    issues.append([sample,name,field,over])
    (root/"report.json").write_text(json.dumps(report,indent=2))
    print(key,len(steps),len(issues),issues[:2],flush=True)


def check_lifecycle():
    scenario = Path("examples/accordion/lifecycle.json")
    proc = subprocess.run([cli,"test","examples/accordion/src/Lifecycle.rv","--scenario",scenario,
                           "--engine","native","--ruvis-path",renderer,"--motion","no-preference","--json"],
                          capture_output=True)
    (root/"lifecycle.trace.json").write_bytes(proc.stdout)
    result = json.loads(proc.stdout)
    assert proc.returncode == 0 and result["ok"], str(result["diagnostics"])[:400]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == len(json.loads(scenario.read_bytes())) == 30
    assert all(step["ok"] for step in result["steps"])
    report["lifecycleSteps"] = len(result["steps"])


check_lifecycle()
for theme in ("light","dark"):
    for scale in (1,2):
        compare(f"{theme}-{scale}",scale)
sys.exit(int(bool(issues)))
