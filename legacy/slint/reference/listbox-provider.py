from pathlib import Path
import csv,json
from PIL import Image,ImageChops,ImageStat
d=Path('.local/listbox-provider')
rows=[]
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
samples=[0,21,49,62,69]
proof=Image.new('RGB',(600,340*len(samples)))
for i in range(72):
    cfg=json.loads((d/f'{i}.json').read_text(encoding="utf-8"))
    pair=[Image.open(d/(f'{p}{i}.png' if p else f'{i}-0.png')).convert('RGB') for p in ('','native-')]
    assert all(im.size==(300,340) for im in pair)
    if i in samples:
        for k,im in enumerate(pair):proof.paste(im,(300*k,340*samples.index(i)))
    delta=ImageChops.difference(*pair)
    boxes=tests[i]['steps'][0]['boxes']
    assert len(boxes)>=11
    for j,(name,x,y,w,h) in enumerate(boxes):
        if name=='fui-Listbox':continue
        if name=='fui-Option':x+=w-106 if cfg['rtl'] else 26;w=80
        if name=='fui-OptionGroup__label':x+=w-80 if cfg['rtl'] else 0;w=80
        err=sum(ImageStat.Stat(delta.crop((x,y,x+w,y+h))).mean)/3
        rows.append([i,cfg['scheme'],j,name,round(err,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','scheme','row','part','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert max(r[-1] for r in rows)<10
