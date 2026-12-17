"""Isolate circle rasterization with identical declarations in both renderers."""
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from evidence import digest

cli,renderer = sys.argv[1:]
root = Path(".local/m10/curved-stroke")
entry = Path("examples/probes/CurvedStroke.ruvue")
ref = json.loads((root/"reference.json").read_text())
if ref["hashes"]!=[digest(root/"web.png")]*5:
    raise ValueError("Unstable circle fixture")
subprocess.run([cli,"render",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--scale","2",
                "--output",str(root/"native.png"),"--json"],check=True,capture_output=True,timeout=150)
files = [entry,Path("tools/reference/curved-stroke.cjs"),Path("tools/reference/stable.cjs"),Path(__file__).relative_to(Path.cwd())]
report = dict(reference=ref,cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},samples={})
for side in ("web","native"):
    im = Image.open(root/(side+".png")).convert("RGB")
    if im.size!=(160,96):
        raise ValueError("Wrong viewport")
    report["samples"][side] = [[[im.getpixel((x,y)) for x in range(center-4,center+4)]
                                  for y in (32,33)] for center in (48,112)]
    print(side,[(outer[4],core[4]) for outer,core in report["samples"][side]])
Path("catalog/curved-stroke.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
