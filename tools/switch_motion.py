"""Compare native switch thumb travel with the browser transition clock."""
import json
import sys
from pathlib import Path
from PIL import Image
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:4]
settled = sys.argv[4:] == ["--settled"]
root = Path("target/switch")
entry = Path("examples/switch/App.ruvue")
reference = json.loads((root/"reference.json").read_bytes())
out = root/("settled" if settled else "motion")/engine
out.mkdir(parents=True, exist_ok=True)
report = dict(cli=digest(Path(cli)), engine=engine, reference=digest(root/"reference.json"),
              component=digest(Path("crates/rufluent/components/forms/RSwitch.ruvue")), cases={}, issues=[])


def center(image, track, scale):
    # Exclude the stroke, then use the two ends of the center line as background candidates.
    y = round((track["y"] + track["height"]/2)*scale)
    left = round((track["x"]+1)*scale)
    right = round((track["x"]+track["width"]-1)*scale)
    row = [image.getpixel((x,y))[:3] for x in range(left,right)]
    background = max(set(row), key=row.count)
    weights = [max(abs(a-b) for a,b in zip(pixel,background)) for pixel in row]
    if not sum(weights):
        raise ValueError("Missing thumb")
    return (left + sum((i+0.5)*w for i,w in enumerate(weights))/sum(weights))/scale


for key, tracks in reference["motion"].items():
    theme, ratio = key.split("-")
    scale = int(ratio)
    rows = reference["cases"][key]["rest"]["rows"]
    for preference in ("no-preference", "reduce"):
        tag = f"{key}-{preference}"
        steps, samples = ([{"advanceMs":200}] if settled else []), []
        for item in tracks:
            if item["preference"] != preference:
                continue
            index = item["index"]
            label = {0:"Read", 4:"Compact"}[index]
            steps.extend([{"click":label},{"pointerMove":[1,1]}])
            elapsed = 0
            for frame in item["frames"]:
                if frame["time"] > elapsed:
                    steps.append({"advanceMs":frame["time"]-elapsed})
                elapsed = frame["time"]
                file = out/f"{tag}-{index}-{item['checked']}-{elapsed}.png"
                steps.append({"screenshot":file.as_posix()})
                samples.append((file, item, frame))
        if len(samples) != 20:
            raise ValueError("Incomplete motion reference")
        scenario = out/f"{tag}.json"
        scenario.write_bytes(json.dumps(steps).encode())
        cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
               "--motion",preference,"--theme",theme,"--scale",ratio,"--scenario",str(scenario),"--json"]
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        trace = json.loads(proc.stdout)
        if proc.returncode or not trace["ok"] or len(trace["steps"])!=len(steps) or not all(s["ok"] for s in trace["steps"]):
            raise RuntimeError(trace.get("diagnostics"))
        (out/f"{tag}-trace.json").write_bytes(json.dumps(trace).encode())
        results = report["cases"][tag] = []
        for file,item,frame in samples:
            row = rows[item["index"]]
            thumb = row["thumb"]
            start = thumb["x"] + thumb["width"]/2
            if not item["checked"]:
                start += row["track"]["width"] - thumb["width"] - 2
            with Image.open(file) as image:
                observed = center(image,row["track"],scale)
            expected = start + frame["x"]
            error = abs(observed-expected)
            results.append(dict(file=file.name,sha256=digest(file),expected=expected,observed=observed,error=error))
            if error>1:
                report["issues"].append([file.name,error])
(out/"report.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),report["issues"][:3])
sys.exit(int(bool(report["issues"])))
