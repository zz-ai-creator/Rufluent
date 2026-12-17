from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import argparse,csv,json
parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['viewer','text-lcd','text-control'],default='viewer')
profile=parser.parse_args().profile
d=Path(__file__).resolve().parents[1]/".local/info"
out=d if profile=="viewer" else d.parent/profile/d.name
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==12 and all(len(c["steps"])==14 for c in cases)
samples=[(0,2),(3,8),(4,1),(6,2),(8,8),(11,2)]
proof=Image.new("RGB",(1120,250*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open((out if prefix else d)/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(560,250)
        if (n,j) in samples:
            y=samples.index((n,j))*250
            proof.paste(a,(0,y));proof.paste(b,(560,y))
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
            if name=="fui-PopoverSurface":
                pad=17 if case["size"]=="large" else 13
                check("text",(x+pad,y+pad,x+w-pad,y+h-pad))
                check("shadow",(x-20,y-20,x+w+20,y+h+20))
        check("frame",(0,0,560,250))
proof.save(out/"proof.png")
with (out/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert len(scores)==600 and max(r[-1] for r in scores)<10
