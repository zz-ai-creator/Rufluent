import csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
d=Path(__file__).resolve().parents[1]/".local/toaster-focus"
proof=Image.new("RGB",(720,92*12),"white")
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for i,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(1024,520)
        diff=abs(np.array(a,float)-np.array(b,float))
        if step["title"]=="origin":
            assert diff[30:].max()==0
            continue
        x,y,w,h=map(round,step["box"])
        area=diff[y:y+h,x:x+w]
        border=diff[y-2:y+h+2,x-2:x+w+2].copy()
        mask=np.ones(border.shape[:2],bool)
        mask[2:-2,2:-2]=False
        for kind,crop in (("card",area),("outline",border[mask])):
            rows.append([n,i,step["key"],step["title"],kind,round(float(crop.mean()),3)])
        if n in (0,3) and i in (0,1,3,7,9,10):
            line=(0,1,3,7,9,10).index(i)+6*int(n==3)
            for k,im in enumerate((a,b)):
                proof.paste(im.crop((x-12,y-12,x+w+12,y+h+12)),(360*k+20,line*92+19))
                ImageDraw.Draw(proof).text((360*k+20,line*92+2),("React" if k==0 else "Slint")+"   "+step["key"]+"   "+step["title"],fill="black")
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","key","focus","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:5],sum(r[-1]>=10 for r in rows))
assert len(rows)==88 and max(r[-1] for r in rows)<10
