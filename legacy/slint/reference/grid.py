import csv,json,sys
partial="--partial" in sys.argv
actions="--actions" in sys.argv
plain="--plain" in sys.argv
modes="--modes" in sys.argv
from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
d=Path(__file__).resolve().parents[1]/".local"/("grid-partial" if partial else "grid-actions" if actions else "grid-plain" if plain else "grid-modes" if modes else "grid")
scores=[]
examples=[(0,4),(1,7),(2,8),(3,10)] if partial else [(0,4),(0,14),(1,20),(2,10)] if actions else [(0,1),(1,4),(2,9),(5,6),(10,11),(12,15)] if plain else [(0,3),(1,7),(4,5),(7,11),(8,5),(10,14)] if modes else [(0,7),(3,12),(4,1),(7,23),(8,3),(14,8)]
proof=Image.new("RGB",(1248,222*len(examples)))
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
if partial:
    assert len(cases)==4 and all(len(c['steps'])==11 for c in cases)
    for case in cases:
        states=[step["state"] for step in case["steps"]]
        assert states[:7]==["D0A0E0"]*7 and states[7:]==["A0D0E0","A0D0E0","A0D0E0","E0D0A0"],states
elif actions:
    assert len(cases)==4 and sum(len(c["steps"]) for c in cases)==98
    assert all(len(c["steps"][-1]["events"].split("-"))==6 for c in cases)
elif plain:
    assert len(cases)==16 and sum(len(c["steps"]) for c in cases)==256
    assert len({(c["mode"],c["rtl"],c["staticHeader"]) for c in cases})==16
    assert all(len(s["boxes"])==12 and min(b[1] for b in s["boxes"])==1 for c in cases for s in c["steps"])
elif modes:
    assert len(cases)==12 and {c["mode"] for c in cases}=={"composite","row_unstable","none"}
    assert sum(len(c["steps"]) for c in cases)==236
else:
    assert len(cases)==16 and {c["id"] for c in cases}==set(range(16))
    assert {c["appearance"] for c in cases}=={"brand","neutral","none"}
    assert sum(len(c["steps"]) for c in cases)==432
    assert sum(bool(s.get("target")) for c in cases for s in c["steps"])==128
for case in cases:
    i=case["id"]
    for j,step in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{i}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(624,222)
        if (i,j) in examples:
            y=examples.index((i,j))*222
            proof.paste(a,(0,y));proof.paste(b,(624,y))
        diff=ImageChops.difference(a,b)
        def score(region,box,mask=None):
            mae=sum(ImageStat.Stat(diff.crop(box),mask).mean)/3
            scores.append([i,j,step["key"],region,round(mae,4)])
        for r,c,x,y,w,h in step["boxes"]:
            if not h: continue
            w=round(x+w)-round(x)
            x=round(x)
            score(f"{r}.{c}",(x,y,x+w,y+h))
            if c==0:
                cx,cy=x+w//2,y+h//2
                score(f"indicator-{r}",(cx-8,cy-8,cx+8,cy+8))
            if (r,c)==(step["row"],step["col"]):
                if not c and not case["single"]: x+=6;w=32
                mask=Image.new("L",(w+4,h+4),255)
                ImageDraw.Draw(mask).rectangle((3,3,w,h),fill=0)
                score("ring",(x-2,y-2,x+w+2,y+h+2),mask)
                # Compare straight edges separately so that a subpixel blur cannot hide
                # in the average of a wide, mostly empty cell. Skip pointer-only focus.
                if plain and step["key"]!="click":
                    for side,edge in (("left",x-2),("right",x+w)):
                        score(side,(edge-1,y+6,edge+3,y+h-6))
        if step["row"]>0 and step["col"]<0:
            _,_,_,y,_,h=next(box for box in step["boxes"] if box[:2]==[step["row"],1])
            mask=Image.new("L",(588,h+5),255)
            ImageDraw.Draw(mask).rectangle((3,3,584,h+1),fill=0)
            score("row-ring",(18,y-2,606,y+h+3),mask)
        if actions:
            assert len(step["controls"])==9
            for k,(x,y,w,h) in enumerate(step["controls"]):
                score(f"action-{k}",(x,y,x+w,y+h))
        score("frame",(0,0,*a.size))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","step","key","region","mae"])
    writer.writerows(scores)
failed=[s for s in scores if s[-1]>=10]
print(len(scores),"areas",len(failed),"failed",sorted(scores,key=lambda s:-s[-1])[:5])
assert scores and not failed
