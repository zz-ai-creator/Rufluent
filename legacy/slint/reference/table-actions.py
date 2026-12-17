from pathlib import Path
import csv,json,math
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/table-actions"
proof=Image.new("RGB",(1120,1040))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(560,520)
        if (n,i) in [(0,1),(7,7)]:
            for k,im in enumerate((a,b)):proof.paste(im,(560*k,520*int(n==7)))
        diff=abs(np.array(a,float)-np.array(b,float))
        button=-1
        for j,(name,x,y,w,h,opacity) in enumerate(step["boxes"]):
            crop=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)]
            if name=="fui-Button":
                button+=1
                if button==step["focus"] and step["key"]!="click":
                    cx=int(x+w/2)
                    top=math.floor(y+0.5)
                    for im in (a,b):
                        edge=np.array(im)[top:top+2,cx,:3]
                        assert (edge==0).all() or (edge==255).all(),(n,i,button,edge)
            assert crop.size
            rows.append([n,i,j,name,round(float(crop.mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert len(rows)==5760 and max(r[-1] for r in rows)<10
