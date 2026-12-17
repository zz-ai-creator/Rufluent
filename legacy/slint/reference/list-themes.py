from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
wrapped="--wrap" in sys.argv
height=520 if wrapped else 220
d=Path(__file__).resolve().parents[1]/'.local'/('list-wrap' if wrapped else 'list-themes')
cases=json.loads((d/'tests.json').read_text(encoding="utf8"))
assert len(cases)==108
rows=[]
proof=Image.new('RGB',(1200,height*5))
samples=[0,5,38,47,52,56,65,92,98,107]
for c in cases:
    n=c['id']
    a,b=[Image.open(d/f'{pre}{n}{post}.png').convert('RGB') for pre,post in [('','-0'),('native-','')]]
    assert a.size==b.size==(300,height)
    if n in samples:
        for i,im in enumerate((a,b)):proof.paste(im,(i*300+600*(samples.index(n)%2),height*(samples.index(n)//2)))
    diff=ImageChops.difference(a,b)
    for name,x,y,w,h in c['steps'][0]['boxes']:
        crop=diff.crop(tuple(map(round,[x,y,x+w,y+h])))
        rows.append([n,c['scheme'],c['rtl'],name,round(sum(ImageStat.Stat(crop).mean)/3,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(['case','scheme','rtl','slot','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==1818 and all(r[-1]<10 for r in rows)
