from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import csv,json
d=Path('.local/nav-provider')
proof=Image.new('RGB',(600,1500))
samples=[(0,2),(1,3),(2,4),(4,5),(5,7)]
rows=[]
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==6
for c in tests:
    i=c['id']
    assert len(c['steps'])==8
    for j,step in enumerate(c['steps']):
        pair=[Image.open(d/f'{p}{i}-{j}.png').convert('RGB') for p in ('','native-')]
        assert all(im.size==(300,300) for im in pair)
        if (i,j) in samples:
            for k,im in enumerate(pair):proof.paste(im,(300*k,300*samples.index((i,j))))
        delta=ImageChops.difference(*pair)
        assert len(step['boxes'])>=4
        for row,box in enumerate(step['boxes']):
            err=sum(ImageStat.Stat(delta.crop(tuple(map(round,box)))).mean)/3
            rows.append([i,j,row,round(err,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','row','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert max(r[-1] for r in rows)<10
