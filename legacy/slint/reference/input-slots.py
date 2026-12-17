from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import sys, csv, json, os, subprocess

d = Path('.local/input-icons' if '--icons' in sys.argv else '.local/input-slots')
cases = json.loads((d/'cases.json').read_text(encoding='utf-8'))
rows = []
for c in cases:
    n = c['id']
    config = d/'sample.json'
    config.write_text(json.dumps({k:c[k] for k in ('icons','scheme','rtl','disabled','appearance')}), encoding='utf-8')
    out = d/f'native-{n}.png'
    subprocess.run(['.local/bin/slint-viewer.exe','--edition','1.19','--backend','winit-skia-software',
                    '--style','fluent','--load-data',config,'--screenshot',out,'gallery/only-input-slots.slint'],
                   env=dict(os.environ,SLINT_SCALE_FACTOR='1'),check=True,timeout=8)
    diff = ImageChops.difference(Image.open(d/f'react-{n}.png').convert('RGB'),Image.open(out).convert('RGB'))
    for i,(left,right,before,after) in enumerate(c['rows']):
        x,y = 10+i%3*240,10+i//3*60
        h = 24+i//3*8
        for name,a,b in [('input',0,220),('left',0,left),('value',left,right),('right',right,220)]:
            region = diff.crop((x+round(a),y,x+round(b),y+h))
            rows.append([n,i,name,round(sum(ImageStat.Stat(region).mean)/3,4)])
with (d/'scores.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['case','index','region','mae'])
    w.writerows(rows)
for name in ['input','left','value','right']:
    group=[r for r in rows if r[2]==name]
    print(name,len(group),sum(r[-1]>=10 for r in group),max(group,key=lambda r:r[-1]))
assert len(rows)==7776 and max(r[-1] for r in rows)<10
