from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
resize='--resize' in sys.argv
mixed=resize or '--mixed' in sys.argv
raised='--elevated' in sys.argv
d=Path(__file__).resolve().parents[1]/".local"/('carousel-resize' if resize else 'carousel-mixed' if mixed else 'carousel-elevated' if raised else 'carousel-groups')
profile=sys.argv[sys.argv.index('--profile')+1] if '--profile' in sys.argv else None
assert profile in (None,'text-lcd','text-control')
out=d.parent/profile/d.name if profile else d
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
if not mixed:assert all(bool(c.get('elevated'))==raised for c in cases)
if resize:
    assert len(cases)==4
    for c in cases:
        assert [s['viewport'] for s in c['steps']]==[360,349,350,351,280,261,262,360]
        assert [s['count'] for s in c['steps']]==([4,4,4,4,5,6,5,4] if c['elevated'] else [3,4,3,3,4,5,5,3])
    samples=[(0,1),(0,2),(1,4),(1,7),(2,5),(2,6),(3,5),(3,6)]
elif mixed:
    assert [len(c['steps']) for c in cases]==[5,5,6,6,6,6,6,6,6,6,7,7]
    assert [c['steps'][0]['count'] for c in cases]==[3,3,4,4,3,3,4,4,4,4,4,4]
    samples=[(0,0),(1,1),(2,3),(5,2),(6,0),(7,3),(8,2),(11,3)]
elif raised:
    assert [len(c['steps']) for c in cases]==[5,5,6,6,6,6,6,6,7,7,7,7]
    assert [c['steps'][0]['count'] for c in cases]==[3,3]+[4]*10
    samples=[(0,0),(1,2),(2,1),(3,3),(4,3),(7,0),(8,3),(11,3)]
else:
    assert [len(c['steps']) for c in cases]==[5,5,6,6,9,9,6,6,5,5,7,7,7,7,7,7]
    assert [c['steps'][0]['count'] for c in cases]==[3,3,4,4,7,7,4,4,3,3,4,4,4,4,4,4]
    samples=[(0,1),(3,3),(4,4),(6,3),(9,1),(10,3),(13,3),(14,0)]
proof=Image.new("RGB",(800,220*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    elevated=case.get('elevated',False)
    widths=case['cardWidth'] if mixed else [case['cardWidth']]*7
    if elevated and case['circular']:
        start=case['steps'][0]['positions']
        for frame in case['steps']:
            if frame['state']==0:
                assert frame['positions']==start,(n,'loop did not settle at initial coordinates')
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open((out if prefix else d)/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(400,220)
        assert b.crop((24,16,276,190)).convert("L").getextrema()[0]!=b.crop((24,16,276,190)).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*220
            proof.paste(a,(0,y));proof.paste(b,(400,y))
        assert len(s['positions'])==7 and (resize or s['count']==case['steps'][0]['count'])
        assert sum(box[0]=='fui-CarouselNavButton' for box in s['boxes'])==s['count']
        if mixed:
            assert len(s['widths'])==len(widths) and all(abs(x-y)<0.001 for x,y in zip(s['widths'],widths))
            if not resize:assert s['groups']==case['steps'][0]['groups']
            assert sum(s['groups'],[])==list(range(7))
        # The sample palette has distinct adjacent fills. Compare actual native edges
        # against rounded React DOM bounds away from text and nav controls.
        end=20+s.get('viewport',360)
        if elevated:
            # Shadows change background pixels. Check the interior fill ends at each card edge.
            for left,width in zip(s['positions'],widths):
                right=left+width
                for inside,outside in [(left,left-1),(right-1,right)]:
                    if 4<=inside<end+16 and 4<=outside<end+16:
                        assert b.getpixel((inside,44))!=b.getpixel((outside,44)),(n,j,left,inside)
        else:
            edges={x for left,width in zip(s['positions'],widths) for x in (left,left+width) if 20<x<end}
            actual={x for x in range(21,end) if b.getpixel((x,44))!=b.getpixel((x-1,44))}
            assert actual==edges,(n,j,actual,edges)
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
        if elevated:
            check("left-inset",(4,20,20,132))
            check("right-inset",(end,20,end+16,132))
        check("frame",(0,0,400,220))
proof.save(out/"proof.png")
with (out/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert len(scores)==(549 if resize else 1302 if mixed else 1563 if raised else 1420) and max(r[-1] for r in scores)<10
