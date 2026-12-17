from pathlib import Path
import csv,json
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/toast"
proof=Image.new("RGB",(1296,1896))
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    a,b,c=[Image.open(d/name).convert("RGB") for name in (f"{n}.png",f"native-{n}-base.png",f"native-{n}-closed.png")]
    assert a.size==b.size==c.size==(648,474)
    kept=Image.open(d/f"native-{n}-kept.png").convert("RGB")
    react_closed=Image.open(d/f"{n}-closed.png").convert("RGB")
    assert np.array_equal(np.asarray(kept),np.asarray(b))
    assert np.array_equal(np.asarray(c)[16:139,16:632],np.asarray(react_closed)[16:139,16:632])
    assert len(c.crop((16,16,632,139)).getcolors(2) or [])==1
    assert np.array_equal(np.asarray(c)[170:],np.asarray(b)[170:])
    if n in (0,3,4,7):
        for k,im in enumerate((a,b)):proof.paste(im,(648*k,474*(0,3,4,7).index(n)))
    diff=abs(np.array(a,float)-np.array(b,float))
    for i,(name,x,y,w,h,weight) in enumerate(case["boxes"]):
        crop=diff[int(y):int(y+h),int(x):int(np.ceil(x+w))]
        rows.append([n,i,name,round(float(crop.mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","index","region","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert len(rows)==328 and max(r[-1] for r in rows)<10
