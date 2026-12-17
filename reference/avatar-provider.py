import csv,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path('.local/avatar-provider')
rows=[]
proof=Image.new('RGB',(1896,3080))
for i in range(18):
    a,b=[Image.open(d/f'{name}-{i}.png').convert('RGB') for name in ('react','native')]
    if i in (0,3,12,13,14):
        y=(0,3,12,13,14).index(i)*616
        proof.paste(a,(0,y));proof.paste(b,(948,y))
    delta=ImageChops.difference(a,b)
    for j,boxes in enumerate(json.loads((d/f'boxes-{i}.json').read_text(encoding="utf-8"))):
        size=[16,20,24,28,32,36,48,56,64,72,96][j//4]
        if j%4==2:
            y=[8,34,64,98,136,178,224,282,348,422,504][j//4]
            boxes=[dict(left=694,right=694+size,top=y,bottom=y+size)]
        assert len(boxes)==(3 if j%4<2 else 1)
        for k,box in enumerate(boxes):
            region=delta.crop(tuple(round(box[n]) for n in ['left','top','right','bottom']))
            assert region.size==(size,size),region.size
            rows.append([i,size,['spread','stack','pie','more'][j%4],k,round(sum(ImageStat.Stat(region).mean)/3,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as file:
    w=csv.writer(file);w.writerow(['case','size','layout','item','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==1584 and max(r[-1] for r in rows)<10
