"""Reproduce checkmark antialiasing with the same SVG path and flat backgrounds."""
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageChops
from evidence import digest

cli,renderer = sys.argv[1:]
root = Path(".local/m10/check-stroke")
entry = Path("examples/probes/CheckStroke.ruvue")
component = Path("crates/rufluent/components/forms/RCheckbox.ruvue")
if entry.read_text().split(' d="')[1].split('"')[0]!=component.read_text().split(' d="')[1].split('"')[0]:
    raise ValueError("Different icon source")
files = [entry,component,Path("tools/reference/check-stroke.cjs"),Path("tools/reference/stable.cjs"),Path("tools/check_stroke.py")]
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
    if any(im.size!=(80*scale,48*scale) for im in images):
        raise ValueError("Incorrect canvas")
    diff = ImageChops.difference(*images)
    samples = []
    for x in (24,56):
        samples.append(dict(center=[im.getpixel((x*scale,24*scale)) for im in images],
                            fill=[im.getpixel((x*scale,16*scale)) for im in images]))
    report["cases"][scale] = dict(native=digest(native),samples=samples,
        changedPixels=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0)))
    print(scale,samples)
Path("catalog/check-stroke.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
