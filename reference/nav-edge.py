from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import json,csv
d=Path(__file__).resolve().parents[1]/'.local/nav-edge'
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==4
proof=Image.new('RGB',(960,220*8))
rows=[]
for c in cases:
    i=c['id']
    assert len(c['steps'])==6
    for j,s in enumerate(c['steps']):
        a,b=[Image.open(d/f'{prefix}{i}-{j}.png').convert('RGB') for prefix in ('','native-')]
        assert a.size==b.size==(480,220)
        diff=ImageChops.difference(a,b)
        def score(name,box):
            x,y,w,h=box
            rect=(round(x),round(y),round(x+w),round(y+h))
            assert rect[2]>rect[0] and rect[3]>rect[1]
            mae=sum(ImageStat.Stat(diff.crop(rect)).mean)/3
            rows.append([i,j,name,round(mae,4)])
        x,y,w,h=s['body']
        score('window',(0,0,480,220))
        score('body',s['body'])
        score('header-line',(x,y-1,w,1))
        score('button',s['first'] if j<3 else s['last'])
        score('top-tip',c['steps'][1]['tip'])
        score('bottom-tip',c['steps'][4]['tip'])
        if j in (1,4):
            assert s['label']==('Pin workspace 1' if j==1 else 'Pin workspace 12')
            top=(2*i+int(j==4))*220
            proof.paste(a,(0,top));proof.paste(b,(480,top))
            tx,ty,tw,th=s['tip']
            if round(tx)<round(x):score('outside-left',(tx,ty,x-tx,th))
            if round(tx+tw)>round(x+w):score('outside-right',(x+w,ty,tx+tw-x-w,th))
        else:assert not s['tip']
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    out=csv.writer(f);out.writerow(['case','step','region','mae']);out.writerows(rows)
print(len(rows),sum(s[-1]>=10 for s in rows),sorted(rows,key=lambda s:-s[-1])[:8])
assert len(rows)>=148 and max(s[-1] for s in rows)<10
