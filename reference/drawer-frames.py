from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/drawer-motion'
cases=json.loads((d/'frames.json').read_text(encoding='utf8'))
assert len(cases)==24
rows=[]
samples=[1,3,8,13,26,32,37,63]
proof=Image.new('RGB',(1080,440*len(samples)))
for c in cases:
    for frame in c['framesAt']:
        n=frame['n']
        a,b=[Image.open(d/f'{prefix}-{n}.png').convert('RGB') for prefix in ('react','native')]
        assert a.size==b.size==(540,440)
        if n in samples:
            for j,im in enumerate((a,b)):proof.paste(im,(j*540,440*samples.index(n)))
        diff=ImageChops.difference(a,b)
        x,y,w,h=map(round,frame['bounds'])
        left,top,right,bottom=max(0,x),max(0,y),min(540,x+w),min(440,y+h)
        if c['position']=='bottom':edge=(0,top-64,540,top)
        elif left>0:edge=(left-64,0,left,440)
        else:edge=(right,0,right+64,440)
        areas={'window':(0,0,540,440),'surface':(left,top,right,bottom),'edge':edge}
        if not c['enter']:areas['trigger']=(16,16,112,48)
        for name,box in areas.items():
            region=diff.crop(box)
            rows.append([n,c['position'],c['rtl'],c['overlay'],c['enter'],frame['ms'],name,round(sum(ImageStat.Stat(region).mean)/3,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['case','position','rtl','overlay','enter','ms','area','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==252 and all(r[-1]<10 for r in rows)
