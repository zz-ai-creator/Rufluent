from pathlib import Path
import csv,json,math
import numpy as np
from PIL import Image
import sys
provider="--provider" in sys.argv
d=Path(__file__).resolve().parents[1]/(".local/table-provider" if provider else ".local/table")
samples=[(0,2),(7,5)]+([(13,0),(34,0)] if provider else [])
proof=Image.new("RGB",(1280,520*len(samples)))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(640,520)
        if (n,i) in samples:
            for k,im in enumerate((a,b)):proof.paste(im,(640*k,520*samples.index((n,i))))
        diff=abs(np.array(a,float)-np.array(b,float))
        for j,(name,x,y,w,h) in enumerate(step["boxes"]):
            crop=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)]
            rows.append([n,i,j,name,round(float(crop.mean()),3)])
            if name=="fui-TableRow" and y<372:
                edge=int(y+h)-int(case["flex"])
                rows.append([n,i,j,"bottom-edge",round(float(diff[edge,20:620].mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert sum(r[0]<8 for r in rows)==3152 and (not provider or len(set(r[0] for r in rows))==36 and len(rows)==4972) and max(r[-1] for r in rows)<10
