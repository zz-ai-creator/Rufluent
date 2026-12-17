"""Compare Persona avatar slot states with the locked Fluent React build."""
from pathlib import Path
import os
import subprocess
from PIL import Image, ImageChops, ImageStat
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]
folder = root / ".local/persona-active"
subprocess.run(["node","reference/persona-active.cjs"],cwd=root,check=True,timeout=45)
viewer = os.environ.get("SLINT_VIEWER",root / ".local/bin/slint-viewer.exe")
os.environ["SLINT_SCALE_FACTOR"]="1"
run_hidden(viewer,"--edition","1.19","--style","fluent","--backend","winit-skia-software",
           "--screenshot",folder/"native.png",folder/"native.slint")
a,b = [Image.open(folder / f"{name}.png").convert("RGB") for name in ("react","native")]
assert a.size==b.size==(864,1040)
diff=ImageChops.difference(a,b)
modes=("unset","inactive","ring","shadow","ring-shadow")
scores_by_case=[]
for row,mode in enumerate(modes*2):
    scores=[]
    for col,size in enumerate((20,28,32,36,40,56)):
        x,y=144*col+24,104*row+20
        pad=6 if size>48 else 4
        region=(x-pad,y-pad,x+size+pad,y+size+pad)
        scores.append(round(sum(ImageStat.Stat(diff.crop(region)).mean)/3,3))
    print(mode,"presence" if row>=5 else "plain",scores)
    scores_by_case.extend(scores)
# Confirm that adding the shadow changes the pixels outside the ring itself.
for image in (a,b):
    for row in (2,7):
        for col,size in enumerate((20,28,32,36,40,56)):
            x,y=144*col+24,104*row+20
            edge=y+size+(6 if size>48 else 4)
            box=(x,edge,x+size,edge+10)
            below=tuple(n+208 if i%2 else n for i,n in enumerate(box))
            assert ImageChops.difference(image.crop(box),image.crop(below)).getbbox(), (row,size)
assert len(scores_by_case)==60 and max(scores_by_case)<10
