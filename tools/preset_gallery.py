"""Exercise a named typography sample through the public Gallery navigation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import os

from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("--engine", choices=["quickjs", "v8"], required=True)
parser.add_argument("--ruvis-path", type=Path, required=True)
parser.add_argument("--theme", choices=["light","dark"])
parser.add_argument("--scale", type=int, choices=[1,2])
args = parser.parse_args()
out = Path("target/preset-gallery").resolve()
out.mkdir(parents=True, exist_ok=True)
if bool(args.theme) != bool(args.scale):
    parser.error("Specify both theme and scale or omit both to run the full matrix")
catalog = json.loads(Path("catalog/themes.json").read_bytes())
binary = None
cases = [(args.theme,args.scale)] if args.theme else [(t,s) for t in ("light","dark") for s in (1,2)]
for theme, scale in cases:
    key = f"{args.engine}-{theme}-{scale}"
    png = out / f"{key}.png"
    scenario = out / f"{key}-steps.json"
    steps = [{"click":"Typography"}]
    tokens = catalog["themes"]["web"+theme.title()+"Theme"]
    for token, spec in catalog["typography"].items():
        label = token[0].upper()+token[1:]
        size = int(tokens[spec["fontSize"][6:-1]].removesuffix("px"))
        weight = int(tokens[spec["fontWeight"][6:-1]])
        steps.extend([{"assertVisible":label},
                      {"assertStyle":{"label":label,"fontSize":size,"fontWeight":weight,
                                      "color":tokens["colorNeutralForeground1"]}}])
    steps.extend([{"assertVisible":"Medium text"},
                  {"assertStyle":{"label":"Medium text","fontSize":14,"fontWeight":500,
                                  "color":tokens["colorNeutralForeground1"]}},
                  {"screenshot":png.as_posix()}, {"click":"Arabic"}, {"assertVisible":"Body1"},
                  {"assertVisible":"مرحبا بالعالم"}, {"click":"English"},
                  {"click":"Buttons"}, {"assertVisible":"Primary"}])
    scenario.write_bytes(json.dumps(steps).encode())
    if binary is None:
        result = subprocess.run([args.cli, "test", "-p", "rufluent-gallery", "--engine", args.engine,
                                 "--scenario", scenario, "--ruvis-path", args.ruvis_path,
                                 "--theme", theme, "--scale", str(scale), "--json"],
                                capture_output=True, timeout=270,
                                env=dict(os.environ, RUVUE_DEV_HOST="off",
                                         RUVUE_OUTPUT_DIR=str(out / "compiled")))
        data = json.loads(result.stdout)
        if not data["ok"] or data["execution"] != "compiled" or data["engine"] != args.engine:
            raise ValueError(data["diagnostics"][:3])
        binary = Path(data["executable"]).resolve(strict=True)
        if not binary.is_relative_to(Path("target").resolve()):
            raise ValueError(binary)
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    else:
        if digest != hashlib.sha256(binary.read_bytes()).hexdigest():
            raise ValueError("Gallery binary changed")
        opts = dict(command="test", theme=theme, scale=scale, scenario=scenario.as_posix())
        result = subprocess.run([binary, json.dumps(opts)], capture_output=True, timeout=60)
        data = json.loads(result.stdout)
        data.setdefault("engine",args.engine)
        data.setdefault("diagnostics",[])
        data.setdefault("ok",result.returncode == 0 and not data["diagnostics"])
    if [s["action"] for s in data["steps"]] != [next(iter(s)) for s in steps]:
        raise ValueError("Incomplete Gallery scenario")
    data["binarySha256"] = digest
    (out / f"{key}.json").write_bytes(json.dumps(data).encode())
    if (result.returncode or not data["ok"] or data["diagnostics"] or data["engine"] != args.engine
            or len(data["steps"]) != len(steps) or not all(s["ok"] for s in data["steps"])):
        raise RuntimeError(data["diagnostics"][:3])
    with Image.open(png) as image:
        if image.size != (960 * scale, 640 * scale):
            raise ValueError(image.size)
    print(key, len(steps), hashlib.sha256(png.read_bytes()).hexdigest(), flush=True)
