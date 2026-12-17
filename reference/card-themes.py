from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/card-themes'
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert {(c['scheme'],c['rtl']) for c in cases}=={(s,r) for s in range(9) for r in [True,False]}
proof=Image.new('RGB',(1920,1800))
samples=[3,12,15]
rows=[]
for c in cases:
    n=c['id']
    a,b=[Image.open(d/f'{pre}{n}.png').convert('RGB') for pre in ('','native-')]
    assert a.size==b.size==(960,600)
    if n in samples:
        for i,im in enumerate((a,b)):proof.paste(im,(i*960,samples.index(n)*600))
    diff=ImageChops.difference(a,b)
    for j,boxes in enumerate(c['boxes']):
        def check(slot,box):
            crop=diff.crop(tuple(map(round,box)))
            rows.append([n,c['scheme'],c['rtl'],j,slot,round(sum(ImageStat.Stat(crop).mean)/3,4)])
        for slot,x,y,w,h in boxes:
            check(slot,(x,y,x+w,y+h))
            if slot=='fui-Card':
                check('top-edge',(x,y-2,x+w,y+2))
                check('left-edge',(x-2,y,x+2,y+h))
                check('right-edge',(x+w-2,y,x+w+2,y+h))
                check('shadow',(x+w,y,x+w+10,y+h))
                if y+h<600:check('bottom-edge',(x,y+h-2,x+w,y+h+2))
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','scheme','rtl','card','slot','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==2144 and all(r[-1]<10 for r in rows)
