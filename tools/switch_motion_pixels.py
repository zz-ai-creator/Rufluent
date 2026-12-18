"""Verify frozen browser frames before comparing each native switch track."""
from collections import Counter
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from evidence import digest

root = Path("target/switch")
folder = Path(sys.argv[1])
settled = sys.argv[2:] == ["--settled"]
frames = json.loads((folder/"frames.json").read_bytes())
reference = json.loads((root/"reference.json").read_bytes())
if len(frames) != 80:
    raise ValueError("Expected two themes, scales, directions and motion preferences at five times")
for name, record in frames.items():
    sha = digest(folder/f"{name}.png")
    if record["hashes"] != [sha]*5 or digest(folder/f"{sha}.png") != sha:
        raise ValueError(("Invalid browser reference",name))

report = dict(reference=digest(folder/"frames.json"),cases={},issues=[])
for engine in ("quickjs","v8"):
    out = root/("settled" if settled else "motion")/engine
    native = json.loads((out/"report.json").read_bytes())
    if native["reference"] != digest(root/"reference.json"):
        raise ValueError("Stale motion reference")
    counts = Counter()
    for tag,records in native["cases"].items():
        key = "-".join(tag.split("-")[:2])
        scale = int(key[-1])
        preference = tag[len(key)+1:]
        for record in records:
            file = out/record["file"]
            if digest(file)!=record["sha256"]:
                raise ValueError(file)
            index, checked, time = file.stem[len(tag)+1:].split("-")
            index = int(index)
            sample = f"{tag}-{checked.lower()}-{time}"
            row, = [r for r in frames[sample]["rows"] if r["index"]==index]
            motion, = [m for m in reference["motion"][key] if m["index"]==index
                       and m["preference"]==preference and m["checked"]==(checked=="True")]
            state, = [f for f in motion["frames"] if f["time"]==int(time)]
            if any(row[k]!=state[k] for k in ("background","ink","border","x")):
                raise ValueError(("Transition changed", sample))
            box = reference["cases"][key]["rest"]["rows"][index]["track"]
            x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
            crops = []
            for path in (folder/f"{sample}.png",file):
                with Image.open(path) as frame:
                    if frame.size!=(240*scale,240*scale):
                        raise ValueError(path)
                    crops.append(frame.convert("RGB").crop((x,y,x+w,y+h)))
            diff = ImageChops.difference(*crops)
            pixels = sum(n for n,c in diff.getcolors(w*h) if any(c))
            cx = round(record["expected"]*scale)-x
            points = {"border":(w//2,0),"ink":(cx,h//2),
                      "background":(w-4*scale if cx<=w//2 else 4*scale,h//2)}
            colors = {k:[im.getpixel(point) for im in crops] for k,point in points.items()}
            case = f"{engine}/{file.name}"
            report["cases"][case]=dict(pixels=pixels,peak=max(c[1] for c in diff.getextrema()),colors=colors)
            for kind,pair in colors.items():
                if pair[0]!=pair[1]:
                    report["issues"].append([case,kind])
                    counts[preference,kind]+=1
            if pixels:
                report["issues"].append([case,"pixels"])
                counts[preference,"pixels"]+=1
    print(engine,counts)
if len(report["cases"])!=320:
    raise ValueError("Incomplete switch matrix")
(folder/("settled.json" if settled else "comparison.json")).write_bytes(json.dumps(report,indent=2).encode())
sys.exit(int(bool(report["issues"])))
