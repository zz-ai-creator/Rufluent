from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import csv,json
d=Path('.local/tree-provider')
proof=Image.new('RGB',(720,800))
samples=[0,7,9,22]
rows=[]
for i in range(24):
    cfg=json.loads((d/f'{i}.json').read_text(encoding="utf-8"))
    pair=[Image.open(d/f'{p}{i}.png').convert('RGB') for p in ('','native-')]
    if i in samples:
        for k,im in enumerate(pair):proof.paste(im,(360*k,200*samples.index(i)))
    delta=ImageChops.difference(*pair)
    for j,depth in enumerate([1,2,3,1,1]):
        x=20+24*depth
        y=20+34*j
        for part,l,r in [('selector',x,x+32),('label',x+32,x+128),('indent',20,x)]:
            if cfg['rtl']:l,r=360-r,360-l
            err=sum(ImageStat.Stat(delta.crop((l,y,r,y+32))).mean)/3
            rows.append([i,j,part,round(err,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','row','part','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert max(r[-1] for r in rows)<10
