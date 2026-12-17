from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import argparse,json,csv
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
profile=parser.parse_args().profile
d=Path(__file__).resolve().parents[1]/'.local/field-controls'
out=d.parent/profile/d.name if profile else d
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==18
rows=[]
proof=Image.new('RGB',(1980,360*3))
examples=[0,3,17]
for t in tests:
    i=t['id']
    a,b=[Image.open((out if prefix else d)/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(990,360)
    if i in examples:
        y=examples.index(i)*360
        proof.paste(a.crop((0,0,990,360)),(0,y));proof.paste(b.crop((0,0,990,360)),(990,y))
    diff=ImageChops.difference(a,b)
    assert len(t['boxes'])==(45 if t['error'] else 36),t
    for name,x,y,w,h in t['boxes']+[['window',0,0,990,360]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        rows.append([i,name,x,y,err])
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert max(r[-1] for r in rows)<10
