from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,sys
batch=int(sys.argv[1]) if len(sys.argv)>1 else 0
d=Path(__file__).resolve().parents[1]/(".local/skeleton"+(f"-{batch}" if batch else ""))
regions=json.loads((d/"regions.json").read_text(encoding="utf-8"))
proof=Image.new("RGB",(2464,1490),"white")
rows=[]
tests=json.loads((d/"tests.json").read_text(encoding="utf-8"))
for case in tests:
    n=case["id"]
    a,b=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert a.size==b.size==(1232,720)
    if n in (4,26 if batch==4 else 90):
        y=745*int(n!=4)
        for k,im in enumerate((a,b)):
            proof.paste(im,(1232*k,y+23))
            ImageDraw.Draw(proof).text((1232*k+10,y+4),["React v9","Slint"][k],fill="black")
    diff=ImageChops.difference(a,b)
    for i,(x,y,w,h) in enumerate(regions):
        assert w==(144 if i%3==0 else h)
        crop=diff.crop((x,y,x+w,y+h))
        err=sum(ImageStat.Stat(crop).mean)/3
        rows.append([n,i,h,["rectangle","square","circle"][i%3],round(err,4)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","index","size","shape","mae"])
    writer.writerows(rows)
for pulse in [False,True]:
    for translucent in [False,True]:
        group=[r for r in rows if tests[r[0]]["pulse"]==pulse and tests[r[0]]["translucent"]==translucent]
        print(pulse,translucent,len(group),round(sum(r[-1] for r in group)/len(group),3),max(group,key=lambda r:r[-1]),sum(r[-1]>=3 for r in group))
assert len(rows)==(4320 if batch==4 else 8640) and all(r[-1]<3 for r in rows)

demo=Image.new("RGB",(740,800))
for k in (0,1):
    im=Image.open(d/f"demo-{1-k}.png").convert("RGB")
    demo.paste(im,(0,400*k))
    for i in range(4):
        y=108+66*i
        avatar=im.crop((40,y-4,94,y+44))
        assert ImageChops.difference(avatar,Image.new("RGB",avatar.size,"white")).getbbox()==(8,4,48,44)
demo.save(d/"loading.png")
