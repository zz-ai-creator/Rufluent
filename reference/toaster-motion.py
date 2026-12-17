import csv,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
suite=sys.argv[1] if len(sys.argv)>1 else "toaster-motion"
d=Path(__file__).resolve().parents[1]/".local"/suite
rows=[]
def strength(im,x,y):
    ink=250-np.asarray(im,dtype=float)[round(y)+12:round(y)+34,int(x)+12:int(x)+31].mean(axis=2)
    return ink.mean()
baseline=strength(Image.open(d/("1.png" if suite=="toaster-interrupt" else "0.png")).convert("RGB"),34,32)
assert baseline>30
proof=Image.new("RGB",(1440,960))
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
if suite=="toaster-interrupt":
    assert [(c["cut"],c["closing"],c["ms"]) for c in cases]==[
        (cut,closing,ms) for cut in (100,300,450) for closing in (False,True)
        for ms in ([0,100,200,300,400,450,500,550,599] if closing else [cut])]
for case in cases:
    assert sorted(b[0] for b in case["boxes"])==["Anchor","One"]
    n=case["id"]
    a,b=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ("","native-")]
    assert a.size==b.size==(360,240)
    if n in (0,2,6,8,12,15,17,23):
        i=(0,2,6,8,12,15,17,23).index(n)
        for k,im in enumerate((a,b)):proof.paste(im,((i%2*2+k)*360,i//2*240))
    diff=abs(np.array(a,float)-np.array(b,float))
    for name,x,y,w,h,opacity in case["boxes"]:
        crop=diff[round(y):round(y)+max(1,round(h)),int(x):int(x+w)]
        visibility=[]
        for im in (a,b):
            if h>=45:
                measured=strength(im,x,y)/baseline
                assert abs(measured-opacity)<0.04,(n,name,measured,opacity)
                visibility.append(round(float(measured),4))
            else:visibility.append("")
        rows.append([n,case["ms"],case["closing"],case["reduced"],name,y,h,opacity,*visibility,round(float(crop.mean()),3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","ms","exit","reduced","title","react-y","height","opacity","chrome-ink","native-ink","mae"])
    w.writerows(rows)
print(len(rows),sorted(rows,key=lambda r:-r[-1])[:4],sum(r[-1]>=10 for r in rows))
assert all(np.isfinite(r[-1]) for r in rows)
assert len(rows)==(60 if suite=="toaster-interrupt" else 72) and max(r[-1] for r in rows)<10
