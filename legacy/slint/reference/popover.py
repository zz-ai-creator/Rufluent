from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
dispatch="--dispatch" in sys.argv
d=Path(__file__).resolve().parents[1]/".local/popover"
profile=sys.argv[sys.argv.index('--profile')+1] if '--profile' in sys.argv else 'viewer'
assert profile in ('viewer','text-lcd','text-control')
output=d if profile=='viewer' else d.parent/profile/'popover'
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==6 and sum(len(c["steps"]) for c in cases)==58
diagnose='--diagnose' in sys.argv
if diagnose:
    assert dispatch
    gray_cases=json.loads((d/'grayscale/tests.json').read_text(encoding='utf-8'))
    assert len(gray_cases)==len(cases)
    diagnostics=[]
samples=[(0,2),(1,7),(2,1),(3,2),(4,8),(5,10),(4,2),(5,4)]
proof=Image.new("RGB",(1040,300*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open((output if prefix else d)/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","dispatch-" if dispatch else "native-")]
        assert a.size==b.size==(520,300)
        if (n,j) in samples:
            y=samples.index((n,j))*300
            proof.paste(a,(0,y));proof.paste(b,(520,y))
        if n in (4,5) and j in (3,5,6):
            assert a.getpixel((212,42))==b.getpixel((212,42)),(n,j,"context trigger fill")
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
            if name=="fui-PopoverSurface":
                if s["key"] in ("Shift+F10","ContextMenu"):
                    assert (x,y,w,h)==(161,57,200,74)
                    for u,v,dx,dy in ((x,95,1,0),(x+w-1,95,-1,0),(330,y,0,1),(330,y+h-1,0,-1)):
                        for im in (a,b):
                            outside,edge,inside=[im.getpixel((u+t*dx,v+t*dy)) for t in (-1,0,1)]
                            assert outside!=edge==inside==a.getpixel((u,v)),(n,j,u,v,outside,edge,inside)
                check("arrow",(x+90,y-8,x+110,y+2))
                if diagnose:
                    other=gray_cases[n]['steps'][j]
                    assert (s['focus'],s['open'],s['key'])==(other['focus'],other['open'],other['key'])
                    rect=next(r for r in other['boxes'] if r[0]==name)
                    assert tuple(map(round,rect[1:]))==(x,y,w,h)
                    gray=Image.open(d/f'grayscale/{n}-{j}.png').convert('RGB')
                    box=(x+90,y-8,x+110,y+2)
                    error=ImageStat.Stat(ImageChops.difference(gray.crop(box),b.crop(box)))
                    diagnostics.append([n,j,scores[-1][-1],round(sum(error.mean)/3,4)])
                tip=6 if case["size"]=="small" else 8
                pixels=[diff.getpixel((x+w//2+dx,y-tip+dy)) for dy in range(2,tip) for dx in range(1-dy,dy-1)]
                scores.append([n,j,s["key"],"arrow-interior",round(sum(sum(rgb) for rgb in pixels)/(3*len(pixels)),4)])
                check("shadow",(x-20,y-20,x+w+20,y+h+20))
        check("frame",(0,0,520,300))
if diagnose:
    with (d/'arrow-diagnostics.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['case','step','rgb','grayscaleChrome']);w.writerows(diagnostics)
    print('Arrow diagnostics',len(diagnostics),[r for r in diagnostics if r[2]>=10])
proof.save(output/("dispatch-proof.png" if dispatch else "proof.png"))
with (output/("dispatch-scores.csv" if dispatch else "scores.csv")).open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert len(scores)==304 and max(r[-1] for r in scores)<10
