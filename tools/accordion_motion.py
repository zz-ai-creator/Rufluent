"""Compare the live accordion transition to paused Fluent animations."""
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
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="accordion-motion-")).resolve()
print(root, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "frames": {}, "issues": []}


def compare(theme, scale, mode):
    key = f"{theme}-{scale}-{mode}"
    data = json.loads((reference / (key+".json")).read_bytes())
    assert data["version"] == "9.75.0"
    states = data["states"]
    assert [(s["phase"],s["ms"]) for s in states] == [
        (phase,t) for phase in ("open","close") for t in (0,1,50,100,150,200)]
    actions, frames = [], []
    for s in states:
        t = s["ms"]
        assert s["inert"] == (s["phase"] == "close")
        if not t:
            assert all(track["timing"]["duration"] == (1 if mode == "reduce" else 200)
                       for track in s["tracks"])
            actions.append({"clickAt":[58,166]})
        else:
            actions.append({"advanceMs": t-previous})
        previous = t
        name = f"{key}-{s['phase']}-{t}.png"
        frames.append((len(actions),name,s))
        actions.extend([{"inspect":"News"},{"inspect":"Tasks"},{"screenshot":(root/name).as_posix()}])
        if t == 200:
            actions.append({"assertVisible" if s["phase"]=="open" else "assertHidden":"News details"})
    scenario = root/(key+".json")
    scenario.write_text(json.dumps(actions))
    p = subprocess.run([cli,"test","-p","rufluent-accordion","--engine","native","--ruvis-path",renderer,
                        "--theme",theme,"--scale",str(scale),"--motion",mode,"--scenario",scenario,"--json"],
                       capture_output=True)
    (root/(key+".trace.json")).write_bytes(p.stdout)
    result = json.loads(p.stdout)
    assert not p.returncode and result["ok"], str(result["diagnostics"])[:360]
    assert result["behavior"]=="rust" and not result["requiresVm"]
    steps = result["steps"]
    assert len(actions)==len(steps) and all(step["ok"] for step in steps)
    for index,name,s in frames:
        assert steps[index]["semantics"]["expanded"] is (s["phase"]=="open")
        delta = abs(steps[index+1]["layoutBounds"]["y"]-s["nextY"])
        entry = report["frames"][name] = {"edge":delta}
        if delta>1:
            report["issues"].append([name,"edge",delta])
        assert s["hashes"] == [hashlib.sha256((reference/name).read_bytes()).hexdigest()]*5
        a,b = [Image.open(path/name).convert("RGB") for path in (reference,root)]
        assert a.size==b.size==(360*scale,480*scale)
        r,g,b = ImageChops.difference(a,b).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        for label,box in (("header",(16,144,344,188)),("band",(16,188,344,208)),("arrow",(314,156,334,176))):
            region = diff.crop(tuple(n*scale for n in box))
            over = sum(region.histogram()[9:])
            entry[label] = [over,region.getextrema()[1]]
            if label!="arrow" and over>region.width*region.height*.01:
                report["issues"].append([name,label,over])
    (root/"report.json").write_text(json.dumps(report,indent=2))
    print(key,len(steps),len(report["issues"]),flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        for mode in ("reduce","no-preference"):
            compare(theme,scale,mode)
sys.exit(int(bool(report["issues"])))
