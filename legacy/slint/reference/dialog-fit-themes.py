from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/dialog-fit-themes'
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==54
rows=[]
proof=Image.new('RGB',(1440,1320))
samples=[4,38,46]
for c in cases:
    n=c['id']
    a,b=[Image.open(d/f'{pre}{n}{post}.png').convert('RGB') for pre,post in [('react-','-base'),('native-','')]]
    assert a.size==b.size==(c['width'],c['height'])
    if n in samples:
        for i,im in enumerate((a,b)):proof.paste(im,(i*720,samples.index(n)*440))
    diff=ImageChops.difference(a,b)
    def check(name,x,y,w,h):
        box=tuple(map(round,[x,y,x+w,y+h]))
        rows.append([n,c['scheme'],c['rtl'],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,3)])
    for name,x,y,w,h,*_ in c['steps'][0]['boxes']:
        check(name or 'dismiss',x,y,w,h)
        if name=='Surface':
            check('top',x,y,w,2)
            check('bottom',x,y+h-2,w,2)
            check('overlay',0,0,c['width'],y)
            if x>0:check('shadow',x-20,y,20,h)
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','scheme','rtl','slot','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==540 and all(r[-1]<10 for r in rows)
