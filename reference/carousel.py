from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,sys
overlay="--overlay" in sys.argv
d=Path(__file__).resolve().parents[1]/".local"/("carousel"+("-overlay" if overlay else "")+("-images" if "--images" in sys.argv else ""))
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert all(bool(c.get('images'))==('--images' in sys.argv) for c in cases)
assert [len(c['steps']) for c in cases]==[16,16,20,20]+([20,20] if overlay else [])
samples=[(0,1),(1,5),(2,1),(2,13),(3,8),(3,18)]
if overlay:
    assert all(c["overlay"] and c["expanded"]==(c["id"]>=4) for c in cases)
    samples=[(0,1),(1,5),(2,4),(3,18),(4,13),(5,8)]
proof=Image.new("RGB",(800,220*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(400,220)
        assert b.crop((24,16,276,190)).convert("L").getextrema()[0]!=b.crop((24,16,276,190)).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*220
            proof.paste(a,(0,y));proof.paste(b,(400,y))
        # For these fixed-width fixtures, each React hit target must be distinct.
        # Pixel comparisons below inspect the matching native button rectangles.
        buttons=[]
        for name,x,y,w,h in s['boxes']:
            if not name.endswith('Button'):continue
            # Fluent's 2px focus ring extends outside the 24px navigation slot.
            if name=='fui-CarouselNavButton' and w==h==28:
                x,y,w,h=x+2,y+2,24,24
            buttons.append((x,y,w,h))
        assert len(buttons)==6+int(case['play'])
        for k,(x,y,w,h) in enumerate(buttons):
            for l,t,bw,bh in buttons[:k]:
                assert x+w<=l or l+bw<=x or y+h<=t or t+bh<=y,(n,j,k,'overlap')
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
        check("frame",(0,0,400,220))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert len(scores)==(1200 if overlay else 760) and max(r[-1] for r in scores)<10
