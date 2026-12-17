from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path('.local/grid-provider')
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==18
samples=[(0,2),(0,3),(3,4),(3,7),(12,0),(14,0)]
proof=Image.new('RGB',(1248,len(samples)*222))
rows=[]
for c in cases:
    i=c['id']
    if i<4:
        assert [x['state'] for x in c['steps']]==['Design//-1/none','Design/A/-1/none','Assets/A/0/ascending','Assets/A/1/ascending','Export/A/1/descending','Export//1/descending','Export/A/1/descending','Export/DAE/1/descending']
    for j,s in enumerate(c['steps']):
        a,b=[Image.open(d/f'{prefix}{i}-{j}.png').convert('RGB') for prefix in ('','native-')]
        assert a.size==b.size==(624,222)
        if (i,j) in samples:
            for k,img in enumerate((a,b)):proof.paste(img,(k*624,samples.index((i,j))*222))
        delta=ImageChops.difference(a,b)
        assert len(s['boxes'])==(12 if s['removed'] else 16)
        for n,box in enumerate(s['boxes']):
            region=delta.crop(tuple(round(box[key]) for key in ('left','top','right','bottom')))
            rows.append([i,j,s['cmd'],n,round(sum(ImageStat.Stat(region).mean)/3,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','action','cell','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==720 and max(r[-1] for r in rows)<10
