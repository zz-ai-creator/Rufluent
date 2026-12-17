from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,math
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
args=parser.parse_args()
d=Path(__file__).resolve().parents[1]/'.local/label'
out=d if not args.profile else d.parent/args.profile/d.name
tests=json.loads((d/'tests.json').read_text(encoding='utf-8'))
assert {(t['scheme'],t['rtl']) for t in tests}=={(i,r) for i in range(9) for r in (True,False)}
assert tests==json.loads((d/'grayscale/tests.json').read_text(encoding='utf-8'))
assert len(tests)==18
assert {t['id'] for t in tests}==set(range(len(tests)))
rows=[]
for t in tests:
    i=t['id']
    a,b=[Image.open((out if prefix=='native-' else d)/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(600,320)
    diff=ImageChops.difference(a,b)
    gray=ImageChops.difference(Image.open(d/'grayscale'/f'{i}.png').convert('RGB'),b)
    for j,item in enumerate(t['boxes']):
        for name,box in item.items():
            if not box:continue
            x,y,w,h=box
            region=(math.floor(x),math.floor(y),math.ceil(x+w),math.ceil(y+h))
            err=sum(ImageStat.Stat(diff.crop(region)).mean)/3
            rows.append([i,j,name,sum(ImageStat.Stat(gray.crop(region)).mean)/3,err])
with (out/'scores.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['case','item','slot','grayChrome','mae']);w.writerows(rows)
for key in ('box','text','mark'):
    group=[r for r in rows if r[2]==key]
    print(key,len(group),"gray failures",sum(r[-2]>=10 for r in group),"RGB failures",sum(r[-1]>=10 for r in group),max(group,key=lambda r:r[-1]))
assert len(rows)==1188 and max(r[-1] for r in rows)<10
