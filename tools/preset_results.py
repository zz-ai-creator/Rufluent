"""Collect reproducible preset evidence, keeping raster differences visible."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

name = sys.argv[1]
suite = "text" if name == "RText" else "typography"
label = "Medium text" if name == "RText" else name[1:]
report = {}
engines = ("quickjs", "v8")
root = Path("target")
web = json.loads((Path(".local/m10")/suite/"reference.json").read_bytes())
if web["version"] != "9.75.0":
    raise ValueError(web["version"])
for theme in ("light", "dark"):
    for scale in (1,2):
        key = f"{theme}-{scale}"
        results = {}
        for engine in engines:
            matrix = json.loads((root / suite / f"{suite}-{engine}.json").read_bytes())
            if matrix["issues"] or matrix["engine"] != engine:
                raise ValueError(matrix["issues"])
            for path, expected in matrix["sources"].items():
                if sha256(Path(path).read_bytes()).hexdigest() != expected:
                    raise ValueError(path)
            case = matrix["cases"][key]
            if case["frames"] != web["cases"][key]["hashes"] or len(set(case["frames"])) != 1:
                raise ValueError("Reference drift")
            if name == "RText":
                if len(case["rows"]) != 14 or case["differentPixels"]:
                    raise ValueError(key)
                row = {metric:max(item[metric] for item in case["rows"])
                       for metric in ("edgeError","inkError","differentPixels")}
            else:
                row, = [r for r in case["rows"] if r["reference"]["text"] == name[1:]]
            if row["edgeError"] > 1 or row["inkError"] > 1:
                raise ValueError(row)
            frames = {}
            for folder, count in [(root/"preset-gallery",44),(root/"presets"/name,10)]:
                source = folder/f"{engine}-{key}.json"
                data = json.loads(source.read_bytes())
                if (not data["ok"] or data["diagnostics"] or data["engine"] != engine
                        or len(data["steps"]) != count or not all(s["ok"] for s in data["steps"])):
                    raise ValueError(source)
                if folder.name == "preset-gallery":
                    steps = json.loads((folder/f"{engine}-{key}-steps.json").read_bytes())
                    if ({"assertVisible":label} not in steps or
                            not any(s.get("assertStyle",{}).get("label")==label for s in steps)):
                        raise ValueError("Missing Gallery checks for "+name)
                with Image.open(source.with_suffix(".png")) as image:
                    frames[folder.name] = sha256(image.convert("RGB").tobytes()).hexdigest()
            alignment = root/"presets"/name/"alignment"/f"{engine}-{key}.json"
            evidence = json.loads(alignment.read_bytes())
            if not evidence["passed"] or not evidence["trace"]["ok"] or evidence["trace"]["engine"]!=engine or evidence["trace"]["diagnostics"]:
                raise ValueError(alignment)
            if len(evidence["boxes"])!=9 or not all(evidence["centerBoxes"][:8]) or evidence["centerBoxes"][8] or max(evidence["errors"])>1:
                raise ValueError(alignment)
            web_source = root/"presets"/name/"web"/f"{key}.png"
            if evidence["hashes"] != [sha256(web_source.read_bytes()).hexdigest()]*5:
                raise ValueError("Stale alignment reference")
            frames["alignmentPixels"] = evidence["differentPixels"]
            frames["alignment"] = sha256(alignment.with_suffix(".png").read_bytes()).hexdigest()
            results[engine] = dict(row=row, frames=frames, presets=case["native"])
        if results["quickjs"] != results["v8"]:
            raise ValueError("Different native evidence: "+key)
        report[key] = results["quickjs"]
        print(key, row["edgeError"], row["inkError"], row["differentPixels"])
(root/"presets"/name/"summary.json").write_bytes(json.dumps(report,indent=2).encode())

for key, result in report.items():
    if result["row"]["differentPixels"] or result["frames"]["alignmentPixels"]:
        raise ValueError(f"{name} {key}: pixel mismatch, see summary.json")
