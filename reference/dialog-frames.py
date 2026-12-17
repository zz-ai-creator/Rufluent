from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
dense='--dense' in sys.argv
d=Path(__file__).resolve().parents[1]/'.local'/('dialog-frames-dense' if dense else 'dialog-frames')
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==(96 if dense else 20)
rows=[]
proof=Image.new('RGB',(1520,420*3))
samples=[5,11,54] if dense else [1,8,12]
for c in cases:
    n=c['id']
    a,b=[Image.open(d/f'{pre}-{n}.png').convert('RGB') for pre in ['react','native']]
    assert a.size==b.size==(760,420)
    if n in samples:
        for i,im in enumerate((a,b)):proof.paste(im,(i*760,samples.index(n)*420))
    diff=ImageChops.difference(a,b)
    x,y,w,h=c['box']
    scale=w/600
    def check(name,box):
        crop=diff.crop(tuple(map(round,box)))
        rows.append([n,c['mode'],c['enter'],c['t'],name,round(sum(ImageStat.Stat(crop).mean)/3,3)])
    check('surface',(x,y,x+w,y+h))
    check('backdrop',(120,0,640,75))
    check('shadow',(x-30,y,x,y+h))
    for name,l,t,r,u in [('title',25,25,185,53),('text',25,61,340,85),('primary',375,97,471,129),('secondary',479,97,575,129)]:
        check(name,(x+l*scale,y+t*scale,x+r*scale,y+u*scale))
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['id','mode','enter','ms','slot','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==7*len(cases) and all(r[-1]<10 for r in rows)
