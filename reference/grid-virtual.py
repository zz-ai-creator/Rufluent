import csv,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path('.local/grid-virtual')
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==108
samples=[0,58,71,85,106]
proof=Image.new('RGB',(1248,len(samples)*440))
rows=[]
for case in cases:
    i=case['index']
    a,b=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(624,440) and len(case['regions'])>=32
    if i in samples:
        for k,image in enumerate([a,b]):proof.paste(image,(624*k,440*samples.index(i)))
    delta=ImageChops.difference(a,b)
    for j,region in enumerate(case['regions']):
        score=sum(ImageStat.Stat(delta.crop(tuple(map(round,region)))).mean)/3
        rows.append([i,case['size'],case['start'],j,round(score,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','size','start','cell','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert max(r[-1] for r in rows)<10
