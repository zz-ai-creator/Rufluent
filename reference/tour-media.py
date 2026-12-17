from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import json,csv
d=Path(__file__).resolve().parents[1]/'.local/tour-media'
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==72
rows=[]
proof=Image.new('RGB',(832,520*6))
examples=[0,7,14,39,64,71]
for t in tests:
    i=t['id']
    a,b=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(416,610)
    if i in examples:
        y=examples.index(i)*520
        proof.paste(a.crop((0,0,416,520)),(0,y));proof.paste(b.crop((0,0,416,520)),(416,y))
    diff=ImageChops.difference(a,b)
    assert len(t['boxes'])==(14 if t['count'] else 17),t
    media=[b for b in t['boxes'] if b[0]=='fui-TeachingPopoverBody__media']
    assert len(media)==1 and media[0][3:]==[t['width']-34,[117,176,288][t['page']]]
    for name,x,y,w,h in t['boxes']+[['window',0,0,416,610]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        rows.append([i,name,x,y,err])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert max(r[-1] for r in rows)<10
