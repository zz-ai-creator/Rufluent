from pathlib import Path
import csv,json,math
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/table-select"
proof=Image.new("RGB",(1280,1120))
rows=[]
empty=0
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(640,560)
        if (n,i) in [(0,1),(7,13)]:
            for k,im in enumerate((a,b)):proof.paste(im,(640*k,560*int(n==7)))
        diff=abs(np.array(a,float)-np.array(b,float))
        for j,(name,x,y,w,h) in enumerate(step["boxes"]):
            if h==0:
                assert case["flex"] and name=="fui-TableSelectionCell" and w==44 and y in (32,224,396)
                assert diff[int(y)-12:int(y)+12,int(x)+8:int(x)+36].max()==0
                empty+=1
                continue
            crop=diff[int(y):math.ceil(y+h),int(x):math.ceil(x+w)]
            assert crop.size
            rows.append([n,i,j,name,round(float(crop.mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert empty==168 and len(rows)==7560 and max(r[-1] for r in rows)<10
