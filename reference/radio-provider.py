from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import json,csv
d=Path(__file__).resolve().parents[1]/'.local/radio-provider'
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==36
rows=[]
proof=Image.new('RGB',(848,128*9))
examples=[0,6,8,14,16,22,24,28,34]
for t in tests:
    i=t['id']
    a,b=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(424,128)
    if i in examples:
        y=examples.index(i)*128
        proof.paste(a.crop((0,0,424,128)),(0,y));proof.paste(b.crop((0,0,424,128)),(424,y))
    diff=ImageChops.difference(a,b)
    assert len(t['boxes'])==12,t
    for name,x,y,w,h in t['boxes']+[['window',0,0,424,128]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        rows.append([i,name,x,y,err])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert max(r[-1] for r in rows)<10
