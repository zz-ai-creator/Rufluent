from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,math
d=Path(__file__).resolve().parents[1]/".local/tags"
proof=Image.new("RGB",(1920,1190),"white")
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8"))+[{"id":f"{state}-{rtl}"} for state in ("focus","hover","down") for rtl in (0,1)]:
    n=case["id"]
    focus=isinstance(n,str)
    pair=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert all(im.size==(960,504) for im in pair)
    if n in (0,7) or (focus and n.startswith("focus")):
        y=1056+64*int(n[-1]) if focus else 528*int(n==7)
        for k,im in enumerate(pair):
            proof.paste(im.crop((0,440,960,504)) if focus else im,(960*k,y if focus else y+23))
            if not focus:ImageDraw.Draw(proof).text((960*k+10,y+4),["React v9","Slint"][k],fill="black")
    diff=ImageChops.difference(*pair)
    base=int(n[-1])*4 if focus else n
    for i,(x,y,w,h) in enumerate(json.loads((d/f"{base}.json").read_text(encoding="utf-8"))):
        if focus and i!=2:continue
        if focus and not n.startswith("focus"):
            x=x+8 if n.endswith("1") else x+w-28
            y+=6
            w=h=20
        pad=4 if focus else 1
        crop=diff.crop((int(x)-pad,int(y)-pad,math.ceil(x+w)+pad,math.ceil(y+h)+pad))
        err=sum(ImageStat.Stat(crop).mean)/3
        rows.append([n,i,n.split("-")[0] if focus else "group" if i<4 else ["text","dismiss","icon","both","avatar","selected","disabled","detail"][(i-4)%8],round(err,3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","index","type","mae"])
    writer.writerows(rows)
for key in sorted(set(r[2] for r in rows)):
    group=[r for r in rows if r[2]==key]
    print(key,round(sum(r[-1] for r in group)/len(group),2),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
assert len(rows)==614 and all(r[-1]<10 for r in rows)
