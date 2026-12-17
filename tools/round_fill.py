"""Reproduce circular fill and border compositing without icons."""
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageChops
from evidence import digest

cli,renderer = sys.argv[1:]
root = Path(".local/m10/round-fill")
entry = Path("examples/probes/RoundFill.ruvue")
files = [entry,Path("tools/reference/round-fill.cjs"),Path("tools/reference/stable.cjs"),Path("tools/round_fill.py")]
ref = json.loads((root/"reference.json").read_text())
report = dict(reference=ref,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},cases={})
for scale in (1,2):
    web = root/f"web-{scale}.png"
    if ref["frames"][str(scale)]!=[digest(web)]*5:
        raise ValueError("Unstable Web capture")
    native = root/f"native-{scale}.png"
    subprocess.run([cli,"render",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--scale",str(scale),
                    "--output",str(native),"--json"],check=True,capture_output=True,timeout=150)
    images = [Image.open(p).convert("RGB") for p in (web,native)]
    if any(im.size!=(128*scale,128*scale) for im in images):
        raise ValueError("Incorrect canvas")
    diff = ImageChops.difference(*images)
    samples = []
    for y in (16,48):
        for x in (16,48,80,112):
            samples.append(dict(outer=[im.getpixel((x*scale,(y-8)*scale)) for im in images],
                                core=[im.getpixel((x*scale,y*scale)) for im in images]))
    for box in ref["bounds"][str(scale)]:
        x,y = [round((box[k]+8)*scale) for k in ("x","y")]
        samples.append(dict(outer=[im.getpixel((x,y-8*scale)) for im in images],
                            core=[im.getpixel((x,y)) for im in images]))
    report["cases"][scale] = dict(native=digest(native),samples=samples,
        changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
    print(scale,samples[-2:])
Path("catalog/round-fill.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
