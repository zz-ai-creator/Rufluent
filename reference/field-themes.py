from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import json,csv
import argparse
from itertools import product
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
args=parser.parse_args()
d=Path(__file__).resolve().parents[1]/'.local/field-themes'
out=d if not args.profile else d.parent/args.profile/d.name
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==18
styles=('outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow')
assert {(t['start'],t['style']) for t in tests}==set(product((0,3,6),styles))
assert {t['id'] for t in tests}==set(range(len(tests)))
rows=[]
proof=Image.new('RGB',(1980,600*3))
examples=[0,6,12]
for t in tests:
    i=t['id']
    a,b=[Image.open((out if prefix=='native-' else d)/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(990,600)
    if i in examples:
        y=examples.index(i)*600
        proof.paste(a.crop((0,0,990,600)),(0,y));proof.paste(b.crop((0,0,990,600)),(990,y))
    diff=ImageChops.difference(a,b)
    assert len(t['boxes'])==84,t
    for name,x,y,w,h in t['boxes']+[['window',0,0,990,600]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        rows.append([i,name,x,y,err])
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert max(r[-1] for r in rows)<10
