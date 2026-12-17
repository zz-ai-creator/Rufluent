from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/portal'
proof=Image.new('RGB',(1120,1200))
samples=[0,3,12,17]
rows=[]
for c in json.loads((d/'tests.json').read_text(encoding="utf-8")):
    i=c['id']
    a,b=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(560,300)
    if i in samples:
        for k,img in enumerate((a,b)):proof.paste(img,(560*k,samples.index(i)*300))
    delta=ImageChops.difference(a,b)
    for x,y,w,h,node in c['boxes']:
        left=x+(36 if c['reverse'] else 12)
        for part,box in [('surface',(x,y,x+w,y+h)),('button',(left,y+28,left+112,y+60)),('label',(left+12,y+32,left+100,y+56)),('side',(x,y+10,x+12,y+78))]:
            score=sum(ImageStat.Stat(delta.crop(box)).mean)/3
            rows.append([i,node,part,round(score,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    out=csv.writer(f);out.writerow(['case','node','part','mae']);out.writerows(rows)
print(len(rows),'regions',sum(r[-1]>=10 for r in rows),'errors',sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==216 and all(r[-1]<10 for r in rows)
