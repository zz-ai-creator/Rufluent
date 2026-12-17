from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/toolbar-stack'
cases=json.loads((d/'tests.json').read_text(encoding='utf8'))
assert len(cases)==72
rows=[]
samples=[0,30,32,50,56,68]
proof=Image.new('RGB',(976,8+sum(round(72*cases[n]['dpi'])+8 for n in samples)),(224,224,224))
top=8
for c in cases:
    n,f=c['id'],c['dpi']
    a,b=[Image.open(d/f'{prefix}{n}.png').convert('RGB') for prefix in ['', 'native-']]
    assert a.size==b.size==(480*f,240*f),(n,a.size,b.size)
    if n in samples:
        w,h=round(208*f),round(72*f)
        for col,im in enumerate((a,b)):
            left,y=round(204*f),round(88*f)
            proof.paste(im.crop((left,y,left+w,y+h)),(4+col*488+(480-w)//2,top))
        top+=h+8
    diff=ImageChops.difference(a,b)
    def score(slot,x,y,w,h):
        crop=diff.crop(tuple(round(v*f) for v in (x,y,x+w,y+h)))
        rows.append([n,f,c['scheme'],c['rtl'],slot,round(sum(ImageStat.Stat(crop).mean)/3,3)])
    for i,(name,x,y,w,h) in enumerate(c['boxes']):
        score(name+str(i),x,y,w,h)
        if i>=3:
            m=c['metrics'][i-3]
            score('glyph'+str(i),*m['icon'])
            score('caption'+str(i),x,m['icon'][1]+m['icon'][3],w,float(m['line'][:-2]))
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',encoding='utf8',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['case','dpi','theme','rtl','region','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==1080 and all(r[-1]<10 for r in rows)
