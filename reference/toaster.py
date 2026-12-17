from pathlib import Path
import csv,json
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/toaster"
proof=Image.new("RGB",(2048,1040))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for state in ("base","closed"):
        a,b=[Image.open(d/name).convert("RGB") for name in (f"{n}.png" if state=="base" else f"{n}-closed.png",f"native-{n}-{state}.png")]
        assert a.size==b.size==(1024,520)
        if n in (0,3) and state=="base":
            for k,im in enumerate((a,b)): proof.paste(im,(1024*k,520*int(n==3)))
        diff=abs(np.array(a,float)-np.array(b,float))
        for name,x,y,w,h,title in case["boxes"]:
            if state=="closed":
                if title=="Seven": continue
                if title=="One": y-=62
            crop=diff[int(y):int(y+h),int(x):int(np.ceil(x+w))]
            rows.append([n,state,title,name,round(float(crop.mean()),3)])
        if state=="closed":
            x=712 if case["rtl"] else 20
            assert diff[94:140,x:x+292].mean()<1
            # Restored focus after a mouse click must not paint a keyboard outline.
            x=20 if case["rtl"] else 712
            assert diff[456:458,x:x+292].mean()<10
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","state","title","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:4],sum(r[-1]>=10 for r in rows))
assert len(rows)==240 and max(r[-1] for r in rows)<10
