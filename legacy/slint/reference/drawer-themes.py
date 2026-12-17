from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
d=Path(__file__).resolve().parents[1]/'.local/drawer-themes'
cases=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(cases)==180
assert len({(c['scheme'],c['nav'],c['rtl'],c['position'],c['small'],c['overlay']) for c in cases})==180
rows=[]
samples=[0,29,48,58,72,91,147,159]
proof=Image.new('RGB',(1080,440*len(samples)),(216,216,216))
for c in cases:
    n=c['id']
    a,b=[Image.open(d/f'{prefix}{n}.png').convert('RGB') for prefix in ['', 'native-']]
    assert a.size==b.size==((480,400) if c['nav'] else (540,440))
    if n in samples:
        for j,im in enumerate([a,b]):proof.paste(im,(j*540,440*samples.index(n)))
    diff=ImageChops.difference(a,b)
    assert len(c['boxes'])==9
    for name,x,y,w,h in c['boxes']+[['window',0,0,*a.size]]:
        if c['nav'] and name.startswith('rdi'): name='AppItemStatic'
        assert w>0 and h>0 and x>=0 and y>=0 and x+w<=a.width and y+h<=a.height,(n,name,x,y,w,h)
        region=diff.crop(tuple(round(v) for v in (x,y,x+w,y+h)))
        rows.append([n,c['scheme'],c['rtl'],c['nav'],name,round(sum(ImageStat.Stat(region).mean)/3,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',encoding='utf8',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['case','theme','rtl','nav','region','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==1800 and all(r[-1]<10 for r in rows)
