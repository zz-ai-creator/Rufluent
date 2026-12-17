import csv, json, math
import argparse
from itertools import product
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
profile=parser.parse_args().profile
import numpy as np
from pathlib import Path
from PIL import Image
d=Path(__file__).resolve().parents[1]/".local/spinner-wrap"
out=d if not profile else d.parent/profile/d.name
rows=[]
proof=Image.new("RGB",(1920,2304))
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
flags=[False,True]
assert len(tests)==16 and {c['id'] for c in tests}==set(range(len(tests)))
labels=['Loading workspace settings','Saving your changes','正在加载工作区设置','Loading']
assert {(c['dark'],c['rtl'],c['label']) for c in tests} == set(product(flags,flags,labels))
assert all(c['phase']==0.5 and not c['reduced'] for c in tests)
for c in tests:
    n=c["id"]
    a,b=[Image.open((out if prefix else d)/f"{prefix}{n}.png").convert("RGB") for prefix in ("","native-")]
    assert a.size==b.size==(960,768)
    if n in (0,2,13):
        for k,im in enumerate((a,b)):proof.paste(im,(960*k,768*(0,2,13).index(n)))
    diff=abs(np.array(a,float)-np.array(b,float))
    for i,(ring,label,_) in enumerate(json.loads((d/f"{n}.json").read_text(encoding="utf8"))):
        for kind,rect in (("ring",ring),("label",label)):
            if not rect:continue
            x,y,w,h=rect
            crop=diff[max(i//6*96,int(y)):min(i//6*96+96,math.ceil(y+h)),int(x):math.ceil(x+w)]
            assert crop.size
            rows.append([n,i,kind,round(float(crop.mean()),3)])
proof.save(out/"proof.png")
with (out/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","index","region","mae"])
    writer.writerows(rows)
for key in ("label","ring"):
    group=[r for r in rows if r[2]==key]
    print(key,len(group),sorted(group,key=lambda x:-x[-1])[:6],sum(r[-1]>=10 for r in group))
assert len(rows)==1408 and all(r[-1]<10 for r in rows)
