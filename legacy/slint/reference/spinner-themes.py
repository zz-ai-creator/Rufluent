from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,math
import argparse
from itertools import product
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
profile=parser.parse_args().profile

d=Path(__file__).resolve().parents[1]/".local/spinner-themes"
out=d if not profile else d.parent/profile/d.name
rows=[]
proof=Image.new('RGB',(1920,9*288))
def ink_bounds(image,box):
    region=image.crop(box)
    bg=Image.new('RGB',region.size,region.getpixel((0,0)))
    bounds=ImageChops.difference(region,bg).convert("L").point(lambda v:255 if v>24 else 0).getbbox()
    assert bounds, (n,i,region.getextrema())
    return bounds
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
flags=[False,True]
assert len(tests)==18 and {c['id'] for c in tests}==set(range(len(tests)))
assert {(c['scheme'],c['rtl']) for c in tests} == set(product(range(9),flags))
assert all(c['phase']==0.5 and not c['reduced'] for c in tests)
for case in tests:
    n=case['id']
    a,b=[Image.open((out if prefix else d)/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert a.size==b.size==(960,768)
    if n%2==0:
        for k,im in enumerate((a,b)):
            for j,row in enumerate((0,4,7)):
                proof.paste(im.crop((0,row*96,960,row*96+96)),(960*k,n//2*288+j*96))
    gray=Image.open(d/f"gray-{n}.png").convert("RGB")
    diff=ImageChops.difference(a,b)
    for i,(ring,label,*_) in enumerate(json.loads((d/f"{n}.json").read_text(encoding="utf-8"))):
        for part,rect in [('ring',ring),('label',label),('background',[i%6*160,i//6*96,8,8])]:
            if not rect:continue
            x,y,w,h=rect
            box=(int(x),int(y),math.ceil(x+w),math.ceil(y+h))
            score=sum(ImageStat.Stat(diff.crop(box)).mean)/3
            edge=gray_error=chrome_error=None
            if part=='label':
                gray_error=round(sum(ImageStat.Stat(ImageChops.difference(gray.crop(box),b.crop(box))).mean)/3,3)
                chrome_error=round(sum(ImageStat.Stat(ImageChops.difference(gray.crop(box),a.crop(box))).mean)/3,3)
                edge=max(abs(x-y) for x,y in zip(ink_bounds(a,box),ink_bounds(b,box)))
            rows.append([case['scheme'],case['rtl'],i,part,round(score,3),gray_error,chrome_error,edge])
proof.save(out/'proof.png')
print("Max label edge difference",max(r[-1] for r in rows if r[3]=='label'))
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['scheme','rtl','index','part','mae','gray_native','gray_chrome','edge_px'])
    writer.writerows(rows)
for part in ['background','ring','label']:
    group=[r for r in rows if r[3]==part]
    print(part,len(group),sum(r[4]>=10 for r in group),max(group,key=lambda r:r[4]))
labels=[r for r in rows if r[3]=="label"]
for k in (4,5,6):
    print("comparison",k,"avg",round(sum(r[k] for r in labels)/len(labels),3),"over threshold",sum(r[k]>=10 for r in labels))
assert len(rows)==18*136 and all(r[4]<10 and (r[-1] or 0)<=1 for r in rows)
