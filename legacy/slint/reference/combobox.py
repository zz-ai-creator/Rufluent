import csv,json
from PIL import Image,ImageStat,ImageChops
from pathlib import Path
d=Path('.local/combobox')
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
proof=Image.new('RGB',(600,1280))
scores=[]
for c in tests:
    i=c['id']
    for phase in ['base','r']:
        pair=[Image.open(d/f'{prefix}{i}-{phase}.png').convert('RGB') for prefix in ('','native-')]
        assert all(im.size==(300,320) for im in pair)
        if phase=='r':
            for k,im in enumerate(pair):proof.paste(im,(300*k,i*320))
        delta=ImageChops.difference(*pair)
        regions={'text':(24,20,230,52),'arrow':(230,20,276,52),'baseline':(24,50,276,52)}
        if phase=='r':
            regions['shadow']=(14,230,286,250)
            for j in range(5):
                regions['option'+str(j)]=(26,56+34*j,274,90+34*j)
                regions['mark'+str(j)]=(30,60+34*j,54,86+34*j)
        for name,(x,y,r,b) in regions.items():
            if c['rtl']:x,r=300-r,300-x
            score=sum(ImageStat.Stat(delta.crop((x,y,r,b))).mean)/3
            scores.append([i,phase,name,round(score,3)])
proof.save(d/'proof.png')
with (d/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(['id','phase','part','mae']);w.writerows(scores)
print(len(scores),sum(s[-1]>=10 for s in scores),sorted(scores,key=lambda s:-s[-1])[:6])
assert len(scores)==68 and max(s[-1] for s in scores)<10
