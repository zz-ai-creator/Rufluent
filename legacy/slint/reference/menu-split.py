from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,os
percent=int(os.getenv("MENU_SPLIT_SCALE","100"))
scale=percent/100
width,height=round(300*scale),round(220*scale)
def pixels(box):
    # Preserve the fractional DOM edges until conversion to physical pixels.
    return tuple(round(v*scale) for v in box)
d=Path(__file__).resolve().parents[1]/".local/menu-split"/(str(percent)+("-multi" if os.getenv("MENU_MULTILINE")=="1" else ""))
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==4 and all(len(c['steps'])==50 for c in cases)
samples=[(0,0),(0,5),(1,8),(1,25),(2,5),(3,27)]
proof=Image.new("RGB",(2*width,height*len(samples)))
multiline=os.getenv("MENU_MULTILINE")=="1"
scores=[]
dividers=[]
for case in cases:
    n=case["id"]
    idle_icon=None
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(width,height)
        assert b.crop(pixels((24,16,276,190))).convert("L").getextrema()[0]!=b.crop(pixels((24,16,276,190))).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*height
            proof.paste(a,(0,y));proof.paste(b,(width,y))
        diff=ImageChops.difference(a,b)
        if j == 0:
            # Measure both idle dividers separately so their coverage cannot
            # disappear into the average for an entire menu item.
            for i, (name,x,y,w,h) in enumerate(s["boxes"]):
                if name != "fui-MenuSplitGroup":
                    continue
                _,sx,sy,sw,sh = s["boxes"][i+2]
                cx,cy = pixels((sx+sw if case["rtl"] else sx,sy+16))
                strip = diff.crop((cx-3,cy-6,cx+3,cy+6))
                dividers.append(max(hi for lo,hi in strip.getextrema()))
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(pixels(box))).mean)/3,4)])
        if multiline:
            assert len(s["details"])==5
            for name,x,y,w,h in s["details"]:
                check(name,(x,y,x+w,y+h))
                if name == "fui-MenuItem__icon":
                    region=pixels((x,y,x+w,y+h))
                    icons=tuple(im.crop(region).tobytes() for im in (a,b))
                    if j == 0:
                        idle_icon=icons
                    if j == len(case["steps"])-1:
                        assert s["target"] == [2,2] and icons == idle_icon, (n,"hover did not clear")
        for name,x,y,w,h in s["boxes"]:
            check(name,(x,y,x+w,y+h))
        if 0<=s['active'] and j>0 and not s.get("target"):
            _,x,y,w,h=[b for b in s['boxes'] if b[0] in ['fui-MenuItem','fui-MenuItemLink']][s['active']]
            check('focus',(x-2,y-2,x+w+2,y+h+2))
            check('focus-top',(x+4,y-2,x+w-4,y))
        check("frame",(0,0,300,220))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
print("Divider peak channel differences", dividers)
assert len(dividers)==8 and max(dividers)<=2
assert len(scores)==(3440 if multiline else 2440) and max(r[-1] for r in scores)<10
