from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import math,csv,json
d=Path(__file__).resolve().parents[1]/".local/tag-group"
proof=Image.new("RGB",(1200,1100),"white")
rows=[]
samples=[(0,5),(0,6),(0,7),(0,9),(4,6),(9,7)]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    for j,step in enumerate(case["steps"],1):
        pair=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ["","native-"]]
        assert all(im.size==(600,160) for im in pair)
        if (n,j) in samples:
            y=182*samples.index((n,j))
            for k,im in enumerate(pair):
                proof.paste(im,(k*600,y+20))
                ImageDraw.Draw(proof).text((k*600+10,y+3),["React v9","Slint"][k]+" / "+step["key"]+" / "+step.get("part",""),fill="black")
        diff=ImageChops.difference(*pair)
        for part,x,y,w,h in step["boxes"]:
            box=(int(x)-2,int(y)-2,math.ceil(x+w)+2,math.ceil(y+h)+2)
            score=sum(ImageStat.Stat(diff.crop(box)).mean)/3
            rows.append([n,j,step["key"],part,part in step["selected"],round(score,3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","step","event","part","selected","mae"])
    writer.writerows(rows)
print(len(rows),max(rows,key=lambda r:r[-1]),sum(r[-1]>=10 for r in rows))
assert len(rows)==1012 and all(r[-1]<10 for r in rows)
