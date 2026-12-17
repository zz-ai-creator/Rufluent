import json,csv,sys
search="--search" in sys.argv
select="--select" in sys.argv
from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
d=Path(__file__).resolve().parents[1]/('.local/tree-search' if search else '.local/tree-select' if select else '.local/tree')
out=d
for profile in ('text-control','text-lcd'):
    if '--'+profile in sys.argv:out=d.parent/profile/d.name
cases=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(cases)==4 and all(len(c['steps'])==(25 if select else 20 if search else 19) for c in cases)
examples=[(0,3),(0,7),(1,17),(1,21),(2,8),(3,11)] if select else [(0,0),(0,5),(1,6),(1,13),(2,11),(3,16)]
proof=Image.new('RGB',(760,300*len(examples)))
scores=[]
diagnostics=[]
for c in cases:
    i=c['id']
    for j,s in enumerate(c['steps']):
        a,b=[Image.open((out if prefix else d)/f'{prefix}{i}-{j}.png').convert('RGB') for prefix in ('','native-')]
        assert a.size==b.size==(380,300)
        diff=ImageChops.difference(a,b)
        if (i,j) in examples:
            y=examples.index((i,j))*300
            proof.paste(a,(0,y));proof.paste(b,(380,y))
        def check(name,rect,mask=None):
            mae=sum(ImageStat.Stat(diff.crop(rect),mask).mean)/3
            scores.append([i,j,s['key'],name,round(mae,4)])
            if mae>=10 and mask is None:
                x,y=a.crop(rect),b.crop(rect)
                # For a grayscale renderer the optimal per-pixel RGB L1 fit
                # is the median channel. Its summed error is max minus min.
                r,g,blue=x.split()
                spread=ImageChops.difference(ImageChops.lighter(ImageChops.lighter(r,g),blue),
                                              ImageChops.darker(ImageChops.darker(r,g),blue))
                gray=ImageStat.Stat(ImageChops.difference(x.convert('L'),y.convert('L'))).mean[0]
                diagnostics.append([i,j,name,round(mae,4),round(gray,4),round(ImageStat.Stat(spread).mean[0]/3,4)])
        check('window',(0,0,380,300))
        if select:
            assert len(s['state'])==len(s['controls'])==len(s['names'].split('-'))
            for k,(x,y,w,h) in enumerate(s['controls']):
                check('indicator-'+str(k),(x+8,y+8,x+24,y+24))
        row=-1
        for region,x,y,w,h in s['boxes']:
            if region=='row': row+=1
            name=s['names'].split('-')[row]
            check(name+'/'+region,(round(x),round(y),round(x+w),round(y+h)))
            if region=='row' and row==s['focus']:
                mask=Image.new('L',(w+4,h+4),255)
                ImageDraw.Draw(mask).rectangle((2,2,w+1,h+1),fill=0)
                check('focus',(x-2,y-2,x+w+2,y+h+2),mask)
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','key','region','mae']);w.writerows(scores)
with (out/'font-diagnostics.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['case','step','region','rgb_mae','luma_mae','best_possible_neutral_rgb_mae']);w.writerows(diagnostics)
print(len(scores),sum(s[-1]>=10 for s in scores),sorted(scores,key=lambda s:-s[-1])[:6])
expected=sum(1+len(s['boxes'])+len(s.get('controls',[]))+int(s['focus']>=0) for c in cases for s in c['steps'])
assert len(scores)==(expected if select or search else 1436) and max(s[-1] for s in scores)<10
