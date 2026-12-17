from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,sys
scoped="--themes" in sys.argv
d=Path(__file__).resolve().parents[1]/(".local/progress-themes" if scoped else ".local/progress")
proof=Image.new("RGB",(1920,1170),"white")
rows=[]
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert {(c["scheme"] if scoped else int(c["dark"]),c["rtl"],c["reduced"],c["phase"]) for c in cases}=={
    (i,rtl,reduced,t/8) for i in range(9 if scoped else 2) for rtl in (False,True) for reduced in (False,True) for t in range(8)}
for case in cases:
    n=case["id"]
    a,b=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert a.size==b.size==(960,560)
    samples=(100,268) if scoped else (4,60)
    if n in samples:
        y=585*samples.index(n)
        for k,im in enumerate((a,b)):
            proof.paste(im,(960*k,y+23))
            ImageDraw.Draw(proof).text((960*k+10,y+4),["React v9","Slint"][k],fill="black")
    diff=ImageChops.difference(a,b)
    for i in range(4):
        if not n%8 :
            x=20+i*240
            y=case["fieldY"]
            for k,(top,h) in enumerate([(484,y-484),(y,4),(y+4,22)]):
                crop=diff.crop((x,top,x+200,top+h))
                rows.append([n,i,20+k,round(sum(ImageStat.Stat(crop).mean)/3,4),max(hi for lo,hi in crop.getextrema())])
        for j in range(20):
            if j<16 and n%8:continue
            x=20+i*240
            y=10+j*24
            h=4 if j%4>=2 else 2
            crop=diff.crop((x,y,x+200,y+h))
            err=sum(ImageStat.Stat(crop).mean)/3
            rows.append([n,i,j,round(err,4),max(hi for lo,hi in crop.getextrema())])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","color","index","mae","max","scheme","rtl","reduced","phase"])
    writer.writerows(r+[cases[r[0]][key] for key in ("scheme","rtl","reduced","phase")] for r in rows)
for k in range(4):
    group=[r for r in rows if (3 if r[2]>=20 else 0 if r[2]<16 else 1 if r[0]<(144 if scoped else 32) else 2)==k]
    print(len(group),sum(r[3] for r in group)/len(group),max(group,key=lambda r:r[3]))
assert len(rows)==(7344 if scoped else 1632) and all(r[3]<(10 if r[2] in (20,22) else 3) for r in rows)
