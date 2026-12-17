from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import json,csv
d=Path(__file__).resolve().parents[1]/'.local/tour-themes'
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==28
rows=[]
proof=Image.new('RGB',(832,230*7))
examples=[0,5,10,15,16,21,26]
fixed={}
for t in tests:
    i=t['id']
    a,b=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==(416,340) and b.size==(832,340)
    key=i%4
    left=b.crop((0,0,416,340))
    assert left.tobytes()==fixed.setdefault(key,left.tobytes()),('leak',i)
    b=b.crop((416,0,832,340))
    if i in examples:
        y=examples.index(i)*230
        proof.paste(a.crop((0,0,416,230)),(0,y));proof.paste(b.crop((0,0,416,230)),(416,y))
    diff=ImageChops.difference(a,b)
    assert len(t['boxes'])==(13 if t['count'] else 16),t
    for name,x,y,w,h in t['boxes']+[['window',0,0,416,340]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        rows.append([i,name,x,y,err])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert max(r[-1] for r in rows)<10
