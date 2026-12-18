"""Replay the fixed Teams high contrast theme separately from OS forced colors."""
import json
from pathlib import Path
import preview
import sys
from PIL import Image, ImageChops
from evidence import digest
from field_geometry import field_box

cli, ruvis, engine, theme = sys.argv[1:]
if engine not in ("quickjs","v8") or theme not in ("light","dark"):
    raise ValueError("Expected <cli> <renderer> quickjs|v8 light|dark")
root = Path("target/contrast")
entry = Path("examples/contrast/App.ruvue")
sources = [entry,Path("tools/contrast.py"),Path("crates/rufluent/themes/RHighContrast.ruvue"),
           *[Path("tools/reference")/f for f in ("contrast.jsx","contrast.cjs","stable.cjs","package-lock.json")],
           Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = dict(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in sorted(sources)},cases={},frames={},hashes={})
for scale in (1,2):
    ref = json.loads((root/f"{scale}.json").read_text())
    if ref["version"]!="9.75.0" or ref["scale"]!=scale:
        raise ValueError("Unexpected React version or scale")
    report["browser"] = ref["browser"]
    def run(action,*args):
        proc = preview.run([cli,action,str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                               "--engine",engine,"--theme",theme,"--scale",str(scale),"--json",*args],capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        return data
    report["hashes"][scale] = ref["frames"]
    if len(ref["frames"])!=10:
        raise ValueError("Missing reference frames")
    for key,hashes in ref["frames"].items():
        if hashes != [digest(root/f"{scale}-{key}-web.png")]*5:
            raise ValueError("Unstable high contrast reference")
    nodes = run("tree")["elements"]
    labels = [b["name"] for b in ref["boxes"]]
    box = ref["boxes"][labels.index("Locked mode")]
    x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
    frames = report["frames"][scale] = []
    for i in range(1,6):
        file = root/"frames"/(ref["frames"]["rest"][i-1]+".png")
        image = Image.open(file).convert("RGB")
        def stroke(row):
            return [list(image.getpixel((col,row))) for col in range(x+5*scale,x+w-5*scale)]
        def runs(row):
            from itertools import groupby
            return [[rgb,len(list(group))] for rgb,group in groupby(stroke(row))]
        frames.append(dict(frame=i,sha256=digest(file),top=runs(y),bottom=runs(y+h-1)))
    if digest(root/f"{scale}-rest-web.png") != frames[-1]["sha256"]:
        raise ValueError("Rest capture differs from the predetermined fifth frame")
    if len({frame["sha256"] for frame in frames}) != 1:
        print(f"{scale}x unstable final frames")

    states = {"rest":labels}
    def shot(key):
        return {"screenshot":(root/f"{engine}-{theme}-{scale}-{key}-native.png").as_posix()}
    def test(steps):
        scenario = root/f"{scale}-test.json"
        scenario.write_text(json.dumps(steps))
        results = run("test","--scenario",str(scenario))["steps"]
        if len(results)!=len(steps) or not all(step["ok"] for step in results):
            raise RuntimeError("Incomplete replay")
    focus = [shot("rest"),*[{"assertDisabled":label} for label in labels[3:]]]
    for label in labels[:3]:
        focus.extend([{"key":"Tab"},{"assertFocused":label},shot(label+"-focus")])
        states[label+"-focus"] = [label]
    test(focus)
    for label in labels[:3]:
        test([{"hover":label},shot(label+"-hover"),{"press":label},shot(label+"-press"),{"release":label}])
        states[label+"-hover"] = states[label+"-press"] = [label]
    for state,targets in states.items():
        prefix = f"{scale}-{state}"
        images = [Image.open(root/((f"{engine}-{theme}-" if side=="native" else "")+f"{prefix}-{side}.png")).convert("RGB") for side in ("web","native")]
        if any(im.size!=(360*scale,328*scale) for im in images):
            raise ValueError("Unexpected viewport")
        diff = ImageChops.difference(*images)
        diff.save(root/f"{engine}-{theme}-{prefix}-diff.png")
        for label in targets:
            box = ref["boxes"][labels.index(label)]
            i, = [index for index,node in enumerate(nodes) if node["label"]==label and node["role"]]
            native = field_box(nodes,i) if nodes[i]["role"]=="TextInput" else nodes[i]["bounds"]
            delta = max(abs(native[k]-box[k]) for k in ("x","y","width","height"))
            x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
            samples = {name:[im.getpixel(point) for im in images] for name,point in
                       (("fill",(x+5*scale,y+5*scale)),("top",(x+w//2,y)),("bottom",(x+w//2,y+h-1)))}
            mismatches = [part for part,(a,b) in samples.items() if a!=b]
            case = prefix+"-"+label
            report["cases"][case] = dict(maxError=delta,samples=samples,differences=mismatches)
            if mismatches or delta>1:
                print(case,delta,mismatches)
(root/f"{engine}-{theme}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
if len(report["cases"])!=30:
    raise ValueError("Incomplete contrast matrix")
unstable = any(len({f["sha256"] for f in frames}) != 1 for frames in report["frames"].values())
sys.exit(int(unstable or any(c["differences"] or c["maxError"]>1 for c in report["cases"].values())))
