from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
import sys,math
dpi=int(sys.argv[1]) if len(sys.argv)>1 else 100
assert dpi in (100,125,150)
scale=dpi/100
def physical(box):
    return tuple(math.floor(v*scale+0.5) for v in box)
width,height=physical((300,220))
d=Path(__file__).resolve().parents[1]/(".local/list-actions"+("" if dpi==100 else f"-{dpi}"))
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==6 and all(len(c["steps"])==34 for c in cases)
samples=[(0,2),(1,5),(2,11),(3,12),(4,24),(5,26)]
proof=Image.new("RGB",(2*width,height*len(samples)))
scores=[]
parts=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(width,height)
        assert b.crop(physical((24,16,276,190))).convert("L").getextrema()[0]!=b.crop(physical((24,16,276,190))).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*height
            proof.paste(a,(0,y));proof.paste(b,(width,y))
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(physical(box))).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            check(name,(x,y,x+w,y+h))
        active=s["active"]
        if active>=0 and s["sub"]>=0 and s["key"] not in ("click","move","down","up"):
            _,x,y,w,h=[box for box in s["boxes"] if box[0]=="fui-Button"][active*3+s["sub"]]
            assert (w,h)==(24,24)
            x,y,w,h=physical((x,y,w,h))
            pixels=diff.crop((x,y,x+w,y+h)).load()
            groups={"corner":[],"edge":[],"icon":[]}
            for u in range(w):
                for v in range(h):
                    dx,dy=min(u,w-1-u),min(v,h-1-v)
                    region="corner" if max(dx,dy)<3*scale else "edge" if min(dx,dy)<2*scale else "icon"
                    groups[region].extend(pixels[u,v])
            for region,values in groups.items():
                parts.append([n,j,region,round(sum(values)/len(values),4),max(values)])
        if active>=0:
            _,x,y,w,h=[box for box in s["boxes"] if box[0]=="fui-ListItem"][active]
            check("focus",(x-2,y-2,x+w+2,y+h+2))
            check("focus-top",(x+4,y-2,x+w-4,y))
            check("focus-bottom",(x+4,y+h,x+w-4,y+h+2))
        check("frame",(0,0,300,220))
proof.save(d/"proof.png")
with (d/"focus-parts.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["case","step","region","mae","peak"]); w.writerows(parts)
for name in ("corner","edge","icon"):
    values=[r[3] for r in parts if r[2]==name]
    print(name,len(values),round(sum(values)/len(values),4),max(values))
    assert len(values)==84
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert max(r[3] for r in parts)<10
assert len(scores)==5744 and max(r[-1] for r in scores)<10
