from pathlib import Path
from PIL import Image,ImageStat,ImageChops
import csv,json
d=Path(__file__).resolve().parents[1]/".local/text-fields"
rows=[]
for c in json.loads((d/"tests.json").read_text(encoding="utf8")):
    i=c["id"]
    a,b=[Image.open(d/f"{k}-{i}.png").convert("RGB") for k in ["react","native"]]
    assert a.size==b.size==(960,600)
    diff=ImageChops.difference(a,b)
    for n,(x,y,w,h) in enumerate(c["boxes"]):
        rtl=c["rtl"]
        left=x+w-112 if rtl else x+5
        for key,box in [("root",(x,y,x+w,y+h)),("text",(left,y+4,left+107,y+h-4)),("baseline",(x,y+h-2,x+w,y+h))]:
            rows.append([i,n,key,round(sum(ImageStat.Stat(diff.crop(box)).mean)/3,3)])
with (d/"scores.csv").open("w",newline="",encoding="utf8") as f:
    w=csv.writer(f)
    w.writerow(["case","item","slot","mae"])
    w.writerows(rows)
for key in ["root","text","baseline"]:
    part=[r for r in rows if r[2]==key]
    print(key,len(part),sum(r[-1]>=10 for r in part),max(part,key=lambda r:r[-1]))
assert len(rows)==1620 and all(r[-1]<10 for r in rows)
