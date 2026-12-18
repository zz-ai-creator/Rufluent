"""Check ProgressBar labels, ordered descriptions, field colors and rail geometry."""
import json
from pathlib import Path
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/progress-fields")
consumer = root / engine
consumer.mkdir(exist_ok=True)
ref = json.loads((root/"reference.json").read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","dark-1","light-2","dark-2"}
report = dict(cases={}, issues=[], cli=digest(Path(cli)), engine=engine, sources={})
for name in ("Cargo.toml","lib.rs","Fields.ruvue"):
    source = Path("examples/progress") / name
    report["sources"][source.as_posix()] = digest(source)
    target = consumer / ("App.ruvue" if name=="Fields.ruvue" else name)
    target.write_bytes(source.read_bytes().replace(b"../../crates/", b"../../../crates/"))
for name in ("crates/rufluent/components/feedback/RProgressBar.ruvue",
             "crates/rufluent/components/forms/RField.ruvue","tools/reference/progress-fields.jsx",
             "tools/reference/progress-fields.cjs","tools/progress_fields.py"):
    report["sources"][name] = digest(Path(name))

for key, case in ref["cases"].items():
    theme, ratio = key.split("-")
    scale = int(ratio)
    reference = root / (key+".png")
    assert case["hashes"] == [digest(reference)]*5 and len(case["rows"])==5

    def run(action,*args):
        cmd = [cli,action,str(consumer/"App.ruvue"),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--motion","no-preference","--engine",engine,"--json",*args]
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        (consumer/f"{key}-{action}.json").write_bytes(proc.stdout.encode())
        if proc.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data.get("diagnostics",[]))
        return data

    nodes = run("tree")["elements"]
    bars = [n for n in nodes if n["role"]=="ProgressBar"]
    path = consumer / (key+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (reference,path)]
    assert all(im.size==(320*scale,400*scale) for im in images)
    results = []
    for bar, row in zip(bars,case["rows"],strict=True):
        label = " ".join(row["label"])
        description = " ".join(row["descriptions"])
        now = float(row["now"]) if row["now"] is not None else None
        if (bar["label"]!=label or not bar["labelledBy"] or bar["valueNow"]!=now
                or (bar["description"] or "")!=description or bar["accessibilityHidden"]
                or len((bar["describedBy"] or "").split())!=len(row["descriptions"])
                or bar["focused"] or row["tabIndex"]!=-1):
            report["issues"].append([key,label,"semantics"])
        box = row["box"]
        delta = max(abs(bar["layoutBounds"][k]-v) for k,v in box.items())
        if delta>1:
            report["issues"].append([key,label,"geometry",delta])
        x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
        region = (x,y,x+w,y+h)
        diff = ImageChops.difference(*(im.crop(region) for im in images))
        pixels = sum(n for n,rgb in diff.getcolors(w*h) if any(rgb))
        if pixels:
            report["issues"].append([key,label,"pixels",pixels])
        if now is not None:
            fill = tuple(map(int,re.findall("[0-9]+",row["fill"])))
            if any(im.getpixel((x+round(w*now/2),y+h//2))!=fill for im in images):
                report["issues"].append([key,label,"fill"])
        results.append(dict(label=label,description=description,edgeError=delta,changedPixels=pixels))
    report["cases"][key]=dict(rows=results,hash=digest(path))
(consumer/"report.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
