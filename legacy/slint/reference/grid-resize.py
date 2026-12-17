from pathlib import Path
import csv,json,math
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/grid-resize"
proof=Image.new("RGB",(1520,880))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(760,220)
        if (n,i) in [(0,0),(0,8),(3,3),(7,10)]:
            for k,im in enumerate((a,b)):proof.paste(im,(760*k,220*[(0,0),(0,8),(3,3),(7,10)].index((n,i))))
        diff=abs(np.array(a,float)-np.array(b,float))
        for j,(name,x,y,w,h) in enumerate(step["boxes"]):
            assert w>0 and h>0 and x>=0 and y>=0 and x+w<=760 and y+h<=220,(n,i,name,x,y,w,h)
            crop=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)]
            assert crop.size and np.isfinite(crop.mean())
            rows.append([n,i,j,name,round(float(crop.mean()),3)])
        if i>=7:
            name="fui-DataGridHeaderCell" if step["row"]==0 else "fui-DataGridCell"
            _,x,y,w,h=[box for box in step["boxes"] if box[0]==name][max(0,step["row"]-1)*3+step["col"]-1]
            ring=diff[y-2:y+h+2,x-2:x+w+2]
            mask=np.ones(ring.shape[:2],bool)
            mask[3:-3,3:-3]=False
            rows.append([n,i,-1,"ring",round(float(ring[mask].mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert len(rows)==1716+48 and max(r[-1] for r in rows)<10
