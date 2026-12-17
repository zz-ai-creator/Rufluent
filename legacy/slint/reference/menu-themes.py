from pathlib import Path
import csv,json
from PIL import Image,ImageChops,ImageStat
d=Path('.local/menu-themes')
rows=[]
samples=[0,7,25,31,33]
proof=Image.new('RGB',(600,252*len(samples)))
for i in range(36):
    cfg=json.loads((d/f'{i}.json').read_text(encoding="utf-8"))
    pair=[Image.open(d/f'{p}{i}.png').convert('RGB') for p in ('','native-')]
    assert all(im.size==(300,252) for im in pair)
    if i in samples:
        for k,im in enumerate(pair):proof.paste(im,(300*k,252*samples.index(i)))
    delta=ImageChops.difference(*pair)
    boxes=json.loads((d/f'{i}.boxes').read_text(encoding="utf-8"))
    assert len(boxes)==6
    for j,(x,y,r,b) in enumerate(boxes):
        for part,l,h in [('check',0,26),('label',26,108),('hint',205,252)]:
            if cfg['rtl']:l,h=252-h,252-l
            err=sum(ImageStat.Stat(delta.crop((x+l,y,x+h,b))).mean)/3
            rows.append([i,cfg['scheme'],j,part,round(err,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','scheme','row','part','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert max(r[-1] for r in rows)<10
