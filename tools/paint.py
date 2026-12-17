"""Compare shared CSS on plain interactive primitives without library styles."""
import json
from pathlib import Path
import preview
import sys

from PIL import Image
from evidence import digest

cli, ruvis = sys.argv[1:3]
custom = "--border" in sys.argv
root = Path(".local/m10") / ("paint-border" if custom else "paint")
entry = Path("examples/probes") / ("PaintBorder.ruvue" if custom else "Paint.ruvue")
scenario = root/"paint.json"
states = ("rest","focus","press","direct")


def shot(state):
    return {"screenshot":(root/f"{state}-native.png").as_posix()}


steps = [shot("rest"), {"key":"Tab"}, {"assertFocused":"Action"}, shot("focus"),
         {"hover":"Action"}, {"press":"Action"}, shot("press"), {"release":"Action"}]
for steps in (steps,[{"hover":"Action"},{"press":"Action"},shot("direct"),{"release":"Action"}]):
    scenario.write_text(json.dumps(steps))
    result = preview.run([cli,"test",str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                             "--scenario",str(scenario),"--json"],capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or len(data["steps"]) != len(steps):
        raise RuntimeError(data["diagnostics"])
sources = [entry,Path("tools/reference/paint.cjs"),Path("tools/paint.py")]
report = dict(computed=json.loads((root/"styles.json").read_text()),browser=json.loads((root/"version.json").read_text()),cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in sources},states={})
for state in states:
    images = [Image.open(root/f"{state}-{side}.png").convert("RGB") for side in ("web","native")]
    if any(im.size != (240,112) for im in images):
        raise ValueError("Unexpected viewport")
    points = dict(outside=(14,32),border=(64,47),fill=(22,24),editorBorder=(116,64),editorFill=(116,78))
    samples = {key:[im.getpixel(point) for im in images] for key,point in points.items()}
    samples["editorPeak"] = [max(rgb for _,rgb in im.crop((19,68,88,92)).getcolors(2000)) for im in images]
    report["states"][state] = samples
    print(state,{key:v for key,v in samples.items() if v[0]!=v[1]})
(Path("catalog") / ("css-border.json" if custom else "css-paint.json")).write_text(json.dumps(report,indent=2)+"\n",newline="\n")
