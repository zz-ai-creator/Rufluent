from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/".local/listbox-scroll"
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==8 and all(len(c["steps"])==21 for c in cases)
samples=[(0,0),(3,5),(4,14),(6,3),(7,17)]
proof=Image.new("RGB",(600,340*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(300,340)
        assert b.crop((24,16,276,190)).convert("L").getextrema()[0]!=b.crop((24,16,276,190)).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*340
            proof.paste(a,(0,y));proof.paste(b,(300,y))
        diff=ImageChops.difference(a,b)
        def check(name,box):
            l,t,r,bottom=box
            if name!="frame":
                t=max(16,t);bottom=min(180,bottom)
                if bottom<=t:return
            box=(l,t,r,bottom)
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
        active=s["active"]
        if active>=0:
            _,x,y,w,h=[box for box in s["boxes"] if box[0]=="fui-Option"][active]
            check("focus",(x-2,y-2,x+w+2,y+h+2))
            check("focus-top",(x+4,y-2,x+w-4,y))
            check("focus-bottom",(x+4,y+h,x+w-4,y+h+2))
        check("frame",(0,0,300,340))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert sum(r[3]=="frame" for r in scores)==168 and max(r[-1] for r in scores)<10
