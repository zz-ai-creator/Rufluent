from pathlib import Path
import csv,json,sys
from PIL import Image,ImageChops,ImageStat

forced='--forced' in sys.argv
pointer=forced or '--pointer' in sys.argv
root=Path(__file__).resolve().parents[1]/'.local'/('swatch-forced' if forced else 'swatch-pointer' if pointer else 'swatch-tab')
out=root.parent/sys.argv[1]/root.name
cases=json.loads((root/'tests.json').read_text(encoding='utf8'))
assert len(cases)==16 and {(c['dark'],c['rtl'],c['size']) for c in cases}=={
    (dark,rtl,size) for dark in (True,False) for rtl in (True,False)
    for size in ('extra-small','small','medium','large')}
order='Red Red Red Green Green Lake Lake Gold Pink Mint Orange Empty Empty Purple Purple Empty Orange Orange'.split()
if pointer:
    order='Red Red Green Green Green Lake Green Lake Empty Purple Empty - - Red Red Red Red Red Red Lake Lake Lake Green'.split()
rows=[]
for n,c in enumerate(cases):
    assert n==c['id'] and c['tab'] and len(c['boxes'])==11
    side={'extra-small':20,'small':24,'medium':28,'large':32}[c['size']]
    pitch=side+(2 if c['size']=='small' else 4)
    for j,(_,x,y,w,h) in enumerate(c['boxes']):
        left=460-side-j%4*pitch if c['rtl'] else 20+j%4*pitch
        assert (x,y,w,h)==(left,20+j//4*pitch,side,side)
    if pointer:
        assert [s['key'] for s in c['steps']]==(
            'Tab move down move up Tab click Tab click Tab Shift+Tab click '
            'move down up move down up move down up move Shift+Tab').split()
        for j in (3,4,21):
            assert c['steps'][j]['target']==[2,2]
    assert [s['state'].split('/')[0] for s in c['steps']]==order
    events=''
    selected='Red'
    for i,s in enumerate(c['steps']):
        if i in ((6,14,17,20) if pointer else (4,6,14,17)):
            selected=order[i]
            events+=selected
        assert s['state']==f'{order[i]}/{events}/{selected}'
        if forced:
            assert c['forced'] and len(s['styles'])==11
            assert all(style[4]==('auto' if j==9 else 'none') for j,style in enumerate(s['styles']))
        a=Image.open(root/f'react-{n}-{i}.png').convert('RGB')
        b=Image.open(out/f'native-{n}-{i}.png').convert('RGB')
        assert a.size==b.size==(480,240)
        if forced:
            canvas=(0,0,0) if c['dark'] else (255,255,255)
            assert a.getpixel((0,0))==b.getpixel((0,0))==canvas
            assert s['styles'][3][0]==('rgb(0, 0, 0)' if c['dark'] else 'rgb(255, 255, 255)')
        diff=ImageChops.difference(a,b)
        for name,x,y,w,h in c['boxes']:
            mae=sum(ImageStat.Stat(diff.crop((x,y,x+w,y+h))).mean)/3
            rows.append([n,i,s['key'],name,mae])
            if name=='Empty' and order[i]=='Empty':
                halo=diff.crop((x-1,y-1,x+w+1,y+h+1))
                rows.append([n,i,s['key'],'Empty with outline',sum(ImageStat.Stat(halo).mean)/3])
with (out/'scores.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['case','step','key','swatch','mae'])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:5])
assert len(rows)==(4080 if pointer else 3216) and all(r[-1]<10 for r in rows)
