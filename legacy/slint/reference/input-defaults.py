import csv, json, os, subprocess
from pathlib import Path
from PIL import Image,ImageChops,ImageStat

d=Path('.local/input-defaults')
tests=json.loads((d/'tests.json').read_text(encoding='utf-8'))
scores=[]
for c in tests:
    key=c['id']
    params={k:c[k] for k in ('scheme','rtl','mode')}
    params['inner-mode']=c['innerMode']
    sample=d/'sample.json'
    sample.write_text(json.dumps(params),encoding='utf-8')
    native=d/f'native-{key}.png'
    subprocess.run(['.local/bin/slint-viewer.exe','--edition','1.19','--style','fluent','--backend','winit-skia-software',
                    '--load-data',sample,'--screenshot',native,'gallery/only-input-defaults.slint'],
                   env=dict(os.environ,SLINT_SCALE_FACTOR='1'),check=True,timeout=10)
    a,b=[Image.open(p).convert('RGB') for p in (d/f'react-{key}.png',native)]
    assert a.size==b.size==(880,224)
    diff=ImageChops.difference(a,b)
    for name,col,x,y,w,h in c['boxes']:
        assert y==dict(Input=12,Textarea=56,Select=136,SpinButton=180)[name]
        assert x==10+220*col and w==200 and h==(68 if name=='Textarea' else 32)
        region=diff.crop((x,y,x+w,y+h))
        mae=sum(ImageStat.Stat(region).mean)/3
        fill=max(diff.getpixel((x+140,y+15)))
        top=max(diff.getpixel((x+140,y)))
        scores.append([key,name,col,round(mae,4),fill,top])
with (d/'scores.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f)
    w.writerow(['case','component','column','mae','fill','top'])
    w.writerows(scores)
for name in ['Input','Textarea','Select','SpinButton']:
    group=[r for r in scores if r[1]==name]
    print(name,len(group),max(r[3] for r in group),sum(r[4]>1 or r[5]>1 for r in group))
assert len(scores)==864 and all(r[3]<10 and max(r[4:])<=1 for r in scores)
