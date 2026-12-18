"""Collect reproducible preset evidence, keeping raster differences visible."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

name = sys.argv[1]
report = {}
engines = ("quickjs", "v8")
root = Path("target")
web = json.loads(Path(".local/m10/typography/reference.json").read_bytes())
if web["version"] != "9.75.0":
    raise ValueError(web["version"])
for theme in ("light", "dark"):
    for scale in (1,2):
        key = f"{theme}-{scale}"
        results = {}
        for engine in engines:
            matrix = json.loads((root / "typography" / f"typography-{engine}.json").read_bytes())
            if matrix["issues"] or matrix["engine"] != engine:
                raise ValueError(matrix["issues"])
            for path, expected in matrix["sources"].items():
                if sha256(Path(path).read_bytes()).hexdigest() != expected:
                    raise ValueError(path)
            case = matrix["cases"][key]
            if case["frames"] != web["cases"][key]["hashes"] or len(set(case["frames"])) != 1:
                raise ValueError("Reference drift")
            row, = [r for r in case["rows"] if r["reference"]["text"] == name[1:]]
            if row["edgeError"] > 1 or row["inkError"] > 1:
                raise ValueError(row)
            frames = {}
            for folder, count in [(root/"preset-gallery",9),(root/"presets"/name,10)]:
                source = folder/f"{engine}-{key}.json"
                data = json.loads(source.read_bytes())
                if (not data["ok"] or data["diagnostics"] or data["engine"] != engine
                        or len(data["steps"]) != count or not all(s["ok"] for s in data["steps"])):
                    raise ValueError(source)
                with Image.open(source.with_suffix(".png")) as image:
                    frames[folder.name] = sha256(image.convert("RGB").tobytes()).hexdigest()
            results[engine] = dict(row=row, frames=frames, presets=case["native"])
        if results["quickjs"] != results["v8"]:
            raise ValueError("Different native evidence: "+key)
        report[key] = results["quickjs"]
        print(key, row["edgeError"], row["inkError"], row["differentPixels"])
(root/"presets"/name/"summary.json").write_bytes(json.dumps(report,indent=2).encode())
