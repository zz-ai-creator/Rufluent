from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json
d=Path(__file__).resolve().parents[1]/".local/menu-trigger"
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert [len(c['steps']) for c in cases]==[23,23,13,6,7,12,9,9]
for case in cases[6:]:
    assert [i for i,s in enumerate(case["steps"]) if s["open"]]==[2,3,5,6]
    assert [case["steps"][i]["key"] for i in (2,5)]==["Shift+F10","ContextMenu"]
samples=[(0,3),(0,5),(0,12),(2,7),(3,0),(4,2),(4,5),(4,6),(5,4),(5,9),(6,2),(6,4),(7,5),(7,7)]
proof=Image.new("RGB",(640,280*len(samples)))
scores=[]
for case in cases:
    n=case["id"]
    for j,s in enumerate(case["steps"]):
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(320,280)
        assert b.crop((24,16,276,190)).convert("L").getextrema()[0]!=b.crop((24,16,276,190)).convert("L").getextrema()[1],(n,j,"blank")
        if (n,j) in samples:
            y=samples.index((n,j))*280
            proof.paste(a,(0,y));proof.paste(b,(320,y))
        if n in (6,7):
            # Keyboard context menus synthesize hover until the pointer moves away.
            assert a.getpixel((44,42))==b.getpixel((44,42)),(n,j,"trigger fill",a.getpixel((44,42)),b.getpixel((44,42)))
        diff=ImageChops.difference(a,b)
        def check(name,box):
            scores.append([n,j,s["key"],name,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,4)])
        for name,x,y,w,h in s["boxes"]:
            x,y,w,h=map(round,(x,y,w,h))
            check(name,(x,y,x+w,y+h))
            if n in (6,7) and name=="fui-MenuPopover":
                # Sample the padding before the focus ring, away from rounded corners.
                assert (x,y,w,h)==(88,49,196,144),(n,j,x,y,w,h)
                for engine,im in (("React",a),("Slint",b)):
                    for side,u,v,dx,dy in (("left",x,120,1,0),("right",x+w-1,120,-1,0),
                                            ("top",154,y,0,1),("bottom",154,y+h-1,0,-1)):
                        outside,edge,inside=[im.getpixel((u+t*dx,v+t*dy)) for t in (-1,0,1)]
                        assert outside!=edge==inside,(n,j,engine,side,outside,edge,inside)
                        assert edge==a.getpixel((u,v)),(n,j,engine,side,edge)
        check("frame",(0,0,320,280))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","key","region","mae"]);w.writerows(scores)
print(len(scores),sum(r[-1]>=10 for r in scores),sorted(scores,key=lambda r:-r[-1])[:6])
assert len(scores)==612 and max(r[-1] for r in scores)<10
