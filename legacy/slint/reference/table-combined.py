from pathlib import Path
import csv,json,math
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/table-combined"
proof=Image.new("RGB",(1120,900))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(560,180)
        if n in (0,7) and i in (1,5,7,11,16):
            k=(1,5,7,11,16).index(i)
            for j,im in enumerate((a,b)):
                if n==0 and k<3:proof.paste(im,(560*j,180*k))
                if n==7 and k>=3:proof.paste(im,(560*j,180*k))
        diff=abs(np.array(a,float)-np.array(b,float))
        for j,(name,x,y,w,h) in enumerate(step["boxes"]):
            crop=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)]
            assert crop.size
            rows.append([n,i,j,name,round(float(crop.mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert len(rows)==3200 and max(r[-1] for r in rows)<10
