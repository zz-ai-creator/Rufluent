from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/'.local/tag-picker-panel'
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==54 and {(t['scheme'],t['rtl'],t['top']) for t in tests}=={
    (s,r,y) for s in range(9) for r in [False,True] for y in [4,290,148]}
rows=[]
samples=[0,11,36,40,42,52]
proof=Image.new('RGB',(832,340*len(samples)))
focus=Image.new('RGB',(832,120*len(samples)))
for t in tests:
    n=t['id']
    a,b=[Image.open(d/f'{prefix}{n}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(416,340)
    if n in samples:
        y=samples.index(n)*340
        proof.paste(a,(0,y));proof.paste(b,(416,y))
    diff=ImageChops.difference(a,b)
    def check(slot,text,box):
        mae=sum(ImageStat.Stat(diff.crop(box)).mean)/3
        rows.append([n,t['scheme'],t['rtl'],t['top'],slot,text,round(mae,4)])
    for slot,x,y,w,h,_,color,bg,text in t['boxes']:
        if y>=340:continue
        check(slot,text,tuple(map(round,(x,y,x+w,min(340,y+h)))))
        if slot=='fui-Listbox':
            check('outline','', (int(x)-2,int(y)-2,int(x+w)+2,min(340,int(y+h)+2)))
    check('window','',(0,0,416,340))
    x,y,w,h=t['boxes'][2][1:5]
    frame=(x-2,y-2,x+w+2,y+h+2)
    check('pointer-first','',frame)
    ka,kb=[Image.open(d/f'{prefix}keyboard-{n}.png').convert('RGB') for prefix in ('','native-')]
    assert ImageChops.difference(ka,a).crop(frame).getbbox(),n
    assert ImageChops.difference(kb,b).crop(frame).getbbox(),n
    if n in samples:
        for row,pair in enumerate(((a,b),(ka,kb))):
            for col,im in enumerate(pair):
                focus.paste(im.crop((0,y-12,416,y+48)),(416*col,samples.index(n)*120+60*row))
    diff=ImageChops.difference(ka,kb)
    check('keyboard-first','',frame)
    for key,edge in [('top',(x-2,y-2,x+w+2,y)),('bottom',(x-2,y+h,x+w+2,y+h+2)),('left',(x-2,y,x,y+h)),('right',(x+w,y,x+w+2,y+h))]:
        check('focus-'+key,'',edge)
proof.save(d/'proof.png')
focus.save(d/'focus.png')
with (d/'scores.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['case','scheme','rtl','top','slot','text','mae']);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==882 and all(r[-1]<10 for r in rows)
