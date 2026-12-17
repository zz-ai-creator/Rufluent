from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,math
import argparse
from itertools import product
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
profile=parser.parse_args().profile
d=Path(__file__).resolve().parents[1]/".local/spinner"
out=d if not profile else d.parent/profile/d.name
proof=Image.new("RGB",(1920,1584),"white")
rows=[]
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
flags=[False,True]
assert len(tests)==64 and {c['id'] for c in tests}==set(range(len(tests)))
assert {(c['dark'],c['rtl'],c['reduced'],c['phase']) for c in tests} == set(product(flags,flags,flags,[i/8 for i in range(8)]))
assert all(c['regions']==c['id']//8*8 and c['phase']==c['id']%8/8 for c in tests)
for case in tests:
    n=case["id"]
    a,b=[Image.open((out if prefix else d)/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert a.size==b.size==(960,768)
    if n in (3,60):
        y=792*int(n==60)
        for k,im in enumerate((a,b)):
            proof.paste(im,(960*k,y+23))
            ImageDraw.Draw(proof).text((960*k+10,y+4),["React v9","Slint"][k],fill="black")
    diff=ImageChops.difference(a,b)
    if n%8==0:gray=ImageChops.difference(Image.open(d/f"gray-{n}.png").convert("RGB"),b)
    regions=json.loads((d/f"{case['regions']}.json").read_text(encoding="utf-8"))
    for i,(ring,label,_) in enumerate(regions):
        for name,rect in [("ring",ring),("label",label)]:
            if not rect or (name=="label" and n%8):continue
            x,y,w,h=rect
            crop=diff.crop((int(x),int(y),math.ceil(x+w),math.ceil(y+h)))
            err=sum(ImageStat.Stat(crop).mean)/3
            control=sum(ImageStat.Stat(gray.crop((int(x),int(y),math.ceil(x+w),math.ceil(y+h)))).mean)/3 if name=="label" else None
            rows.append([n,i,name,round(control,3) if control is not None else "",round(err,3)])
proof.save(out/"proof.png")
with (out/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","index","region","gray","mae"])
    writer.writerows(rows)
for key in ["label","ring"]:
    for start in range(0,64,8):
        group=[r for r in rows if r[2]==key and start<=r[0]<start+8]
        print(key,start,round(sum(r[-1] for r in group)/len(group),2),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
assert len(rows)==3392 and all(r[-1]<10 for r in rows)
