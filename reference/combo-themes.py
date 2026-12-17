import csv,json,collections,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path('.local/dropdown-themes' if '--dropdown' in sys.argv else '.local/combo-themes')
scores=[]
samples=[0,7,24,30]
proof=Image.new('RGB',(1680,656*len(samples)))
for i in range(36):
    cfg=json.loads((d/f'{i}.json').read_text(encoding="utf-8"))
    boxes=json.loads((d/f'{i}.boxes').read_text(encoding="utf-8"))
    assert len(boxes)==36
    pair=[Image.open(d/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    if i in samples:
        for k,im in enumerate(pair):proof.paste(im,(840*k,656*samples.index(i)))
    delta=ImageChops.difference(*pair)
    for j,box in enumerate(boxes):
        x,y,w,h=[box[k] for k in ('x','y','w','h')]
        expected=[24,32,40][j//3%3]
        if '--dropdown' in sys.argv:
            assert cfg['dropdown']
            if cfg['scheme']>=7:expected=[26,36,42][j//3%3]
            if j//9==1:expected-=2 if cfg['scheme']>=7 else 1
        assert (w,h)==(252,expected),(i,j,w,h,expected)
        assert box['disabled']==(j%3==2) and box['invalid']==str(j%3==1).lower()
        for part,l,t,r,b in [('text',3,3,136,h-3),('icon',208,3,249,h-3),('top',0,0,w,2),('bottom',0,h-2,w,h),('side',0,2,2,h-2),('fill',140,4,200,h-4)]:
            if cfg['rtl']:l,r=w-r,w-l
            score=sum(ImageStat.Stat(delta.crop((x+l,y+t,x+r,y+b))).mean)/3
            scores.append([i,j,j//9,h,j%3,part,round(score,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','field','appearance','height','state','part','mae']);writer.writerows(scores)
bad=[s for s in scores if s[-1]>=10]
print(len(scores),len(bad),collections.Counter((s[2],s[5]) for s in bad),sorted(scores,key=lambda s:-s[-1])[:4])
assert len(scores)==7776 and not bad
