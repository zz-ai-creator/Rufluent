"""Compare the same label with normal, nowrap and default text wrapping."""
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageChops
from evidence import digest

cli,renderer = sys.argv[1:]
root = Path(".local/m10/after-text")
entry = Path("examples/probes/AfterText.ruvue")
report = json.loads((root/"reference.json").read_text())
files = [entry,Path("tools/after_text.py"),Path("tools/reference/after-text.cjs"),Path("tools/reference/stable.cjs")]
report.update(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},issues=[])
for scale in (1,2):
    web = root/f"row-{scale}.png"
    if report["frames"][str(scale)]!=[digest(web)]*5:
        raise ValueError("Unstable text capture")
    native = root/f"native-{scale}.png"
    def run(command,*args):
        proc = subprocess.run([cli,command,str(entry),"--backend","ruvis","--ruvis-path",renderer,
                               "--scale",str(scale),"--json",*args],capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        return data
    run("render","--output",str(native))
    nodes = [n for n in run("tree")["elements"] if n["text"]=="After"]
    images = [Image.open(file).convert("RGB") for file in (web,native)]
    for name,row,node in zip(("normal","nowrap","default"),report["cases"][str(scale)],nodes,strict=True):
        y = round((row["y"]+10)*scale)
        crops = [im.crop((0,y-16*scale,144*scale,y+16*scale)) for im in images]
        ink = [ImageChops.difference(c, Image.new("RGB",c.size,"white")).getbbox() for c in crops]
        row.update(mode=name,layout=node["layoutBounds"],paint=node["bounds"],ink=ink)
        print(scale,name,node["layoutBounds"],ink)
        if not all(ink) or max(abs(a-b) for a,b in zip(*ink))>scale:
            report["issues"].append([scale,name,ink])
Path("catalog/after-text.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(report["issues"])))
