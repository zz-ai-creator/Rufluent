from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,math
import argparse
from itertools import product
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
parser.add_argument('--messages',action='store_true')
args=parser.parse_args()
messages=args.messages
d=Path(__file__).resolve().parents[1]/('.local/field-messages' if messages else '.local/field-wrap')
out=d if not args.profile else d.parent/args.profile/d.name
tests=json.loads((d/'tests.json').read_text(encoding='utf-8'))
assert len(tests)==36
assert tests==json.loads((d/'grayscale/tests.json').read_text(encoding='utf-8'))
assert {(t['scheme'],t['rtl'],t['horizontal']) for t in tests}==set(product(range(9),(True,False),(True,False)))
assert {t['id'] for t in tests}==set(range(len(tests)))
rows=[]
for t in tests:
    i=t['id']
    a,b,c=[Image.open((out if prefix=='native-' else d)/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-','grayscale/')]
    assert a.size==b.size==c.size==(960,540)
    diffs=[ImageChops.difference(other,b) for other in (c,a)]
    for j,item in enumerate(t['boxes']):
        for name,x,y,w,h in item:
            region=(math.floor(x),math.floor(y),math.ceil(x+w),math.ceil(y+h))
            rows.append([i,j,name,*[round(sum(ImageStat.Stat(diff.crop(region)).mean)/3,3) for diff in diffs]])
with (out/'scores.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['case','item','slot','grayChrome','mae']);w.writerows(rows)
for key in sorted(set(r[2] for r in rows)):
    group=[r for r in rows if r[2]==key]
    print(key,len(group),sum(r[-2]>=10 for r in group),sum(r[-1]>=10 for r in group),max(group,key=lambda r:r[-1]))
assert len(rows)==(2268 if messages else 1836) and max(r[-1] for r in rows)<10
