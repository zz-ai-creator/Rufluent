from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,math
d=Path(__file__).resolve().parents[1]/".local/interaction-tags"
proof=Image.new("RGB",(2240,1120),"white")
rows=[]
states=["primary","select","secondary"]+[f"{key}{i}{j}" for key in ("over","press") for i in range(3) for j in range(2)]
for n in list(range(8))+[f"{state}-{rtl}" for rtl in range(2) for state in states]:
    live=isinstance(n,str)
    pair=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert all(im.size==(1120,432) for im in pair)
    diff=ImageChops.difference(*pair)
    base=int(n[-1])*4 if live else n
    regions=json.loads((d/f"{base}.json").read_text(encoding="utf-8"))
    if live:
        state=n.split("-")[0]
        row=int(state[-2]) if state[-1].isdigit() else 0
    for k,im in enumerate(pair):
        if n in [0,7]:
            y=456*int(n==7)
            proof.paste(im,(1120*k,y+23))
            ImageDraw.Draw(proof).text((1120*k+10,y+4),["React v9","Slint"][k],fill="black")
        if live:
            ix=states.index(state)
            proof.paste(im.crop((0,48*row,110,48*row+48)),(1120*k+110*(ix%10),920+48*(2*int(n[-1])+ix//10)))
    for i,(x,y,w,h) in enumerate(regions):
        if live and i not in (row*15,row*15+1):continue
        pad=3 if live else 0
        crop=diff.crop((int(x)-pad,int(y)-pad,math.ceil(x+w)+pad,math.ceil(y+h)+pad))
        err=sum(ImageStat.Stat(crop).mean)/3
        rows.append([n,i,("action" if live else "rest")+("-secondary" if w in (24,32) else "-primary"),round(err,3)])
proof.save(d/"proof.png")

with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","index","type","mae"])
    writer.writerows(rows)
for key in sorted(set(r[2] for r in rows)):
    group=[r for r in rows if r[2]==key]
    print(key,round(sum(r[-1] for r in group)/len(group),2),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
assert len(rows)==1140 and all(r[-1]<10 for r in rows)
