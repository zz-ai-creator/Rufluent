from PIL import Image,ImageChops,ImageStat
from pathlib import Path
import argparse,csv,json
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['text-lcd','text-control'])
parser.add_argument('--themes',action='store_true')
parser.add_argument('--diagnose',action='store_true')
args=parser.parse_args()
profile=args.profile
scoped=args.themes
d=Path(__file__).resolve().parents[1]/('.local/tag-picker-themes' if scoped else '.local/tag-picker-wrap')
out=d.parent/profile/d.name if profile else d
tests=json.loads((d/'tests.json').read_text(encoding="utf-8"))
assert len(tests)==(162 if scoped else 18)
assert {(t["scheme"],t["size"],t["rtl"],t["width"]) for t in tests}=={
    (s,size,rtl,w) for s in (range(9) if scoped else [-1]) for size in ("medium","large","extra-large") for rtl in (False,True) for w in (250,300,344)}
diagnose=args.diagnose
if diagnose:
    grayscale=json.loads((d/'grayscale/tests.json').read_text(encoding='utf-8'))
    assert tests==grayscale,'Chrome changed layout with LCD text disabled'
    comparison=[]
rows=[]
proof=Image.new('RGB',(832,292*6))
examples=[0,39,109,125,132,161] if scoped else [0,4,6,11,13,17]
for t in tests:
    i=t['id']
    a,b=[Image.open((out if prefix else d)/f'{prefix}{i}.png').convert('RGB') for prefix in ('','native-')]
    assert a.size==b.size==(416,340)
    if i in examples:
        y=examples.index(i)*292
        proof.paste(a.crop((0,0,416,292)),(0,y));proof.paste(b.crop((0,0,416,292)),(416,y))
    if diagnose:
        other=ImageChops.difference(Image.open(d/'grayscale'/f'{i}.png').convert('RGB'),b)
    diff=ImageChops.difference(a,b)
    assert sum(box[0]=='fui-Tag' for box in t['boxes'])==len(t['initial'])
    for name,x,y,w,h in t['boxes']+[['window',0,0,416,340]]:
        err=sum(ImageStat.Stat(diff.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
        if diagnose and name=='fui-Tag__primaryText':
            diagnostic=sum(ImageStat.Stat(other.crop(tuple(map(round,[x,y,x+w,y+h])))).mean)/3
            comparison.append([i,t['scheme'],t['size'],t['rtl'],x,y,err,diagnostic])
        rows.append([i,t["scheme"],t["size"],t["rtl"],t["width"],name,x,y,err])
if diagnose:
    assert len(comparison)==len(tests)*6
    with (out/'text-diagnostics.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['case','scheme','size','rtl','x','y','rgb','grayChrome'])
        writer.writerows(comparison)
    print('Labels',len(comparison),'over threshold with LCD disabled',sum(r[-1]>=10 for r in comparison),
          'RGB failures below threshold with LCD disabled',sum(r[-2]>=10>r[-1] for r in comparison))
proof.save(out/'proof.png')
with (out/'scores.csv').open('w',newline='',encoding="utf-8") as f:
    writer=csv.writer(f);writer.writerow(['case','scheme','size','rtl','width','slot','x','y','mae']);writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:4])
assert len(rows)==len(tests)*24 and max(r[-1] for r in rows)<10
