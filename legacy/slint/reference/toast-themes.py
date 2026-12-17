from pathlib import Path
import csv,json,sys
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/toast-themes"
proof=Image.new("RGB",(1296,1896))
rows=[]
tests=json.loads((d/"tests.json").read_text(encoding="utf-8"))
diagnose="--diagnose" in sys.argv
if diagnose:
    assert tests==json.loads((d/"grayscale/tests.json").read_text(encoding="utf-8"))
    labels=[]
for case in tests:
    n=case["id"]
    a,b=[Image.open(d/name).convert("RGB") for name in (f"{n}.png",f"native-{n}.png")]
    assert a.size==b.size==(648,474)
    if n in (0,15,24,30):
        for k,im in enumerate((a,b)):proof.paste(im,(648*k,474*(0,15,24,30).index(n)))
    if diagnose:
        control=Image.open(d/"grayscale"/f"{n}.png").convert("RGB")
        delta=abs(np.array(control,float)-np.array(b,float))
    diff=abs(np.array(a,float)-np.array(b,float))
    mono=abs(np.array(a.convert('L'),float)-np.array(b.convert('L'),float))
    for i,(name,x,y,w,h,weight) in enumerate(case["boxes"]):
        crop=diff[int(y):int(y+h),int(x):int(np.ceil(x+w))]
        gray=mono[int(y):int(y+h),int(x):int(np.ceil(x+w))]
        if diagnose and name=="fui-Link":
            other=delta[int(y):int(y+h),int(x):int(np.ceil(x+w))]
            labels.append([n,i,round(float(crop.mean()),3),round(float(other.mean()),3)])
        rows.append([n,i,name,round(float(gray.mean()),3),round(float(crop.mean()),3)])
if diagnose:
    assert len(labels)==540
    with (d/"link-diagnostics.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["case","index","rgb","grayscaleChrome"]);w.writerows(labels)
    print(len(labels),"links, LCD disabled",sum(r[-1]>=10 for r in labels),"failures, max",max(r[-1] for r in labels))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","index","region","gray_mae","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:6],sum(r[-1]>=10 for r in rows))
assert len(rows)==1476 and max(r[-1] for r in rows)<10
