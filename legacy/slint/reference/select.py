from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv
d=Path(__file__).resolve().parents[1]/".local/select"
proof=Image.new("RGB",(1728,1128),"white")
rows=[]
for n in range(4):
    for state in ["","-hover","-focus"]:
        pair=[Image.open(d/f"{prefix}{n}{state}.png").convert("RGB") for prefix in ["","native-"]]
        assert all(im.size==(864,540) for im in pair)
        diff=ImageChops.difference(*pair)
        if n in (0,3) and state=="-focus":
            y=564*int(n==3)
            for k,im in enumerate(pair):
                proof.paste(im,(864*k,y+23))
                ImageDraw.Draw(proof).text((864*k+10,y+4),["React v9","Slint"][k],fill="black")
        for i in range(1 if state else 36):
            col,j=divmod(i,9)
            x=12+216*col
            y=10+58*j
            h=[24,32,40][j%3]
            for key,left,right in [("field",0,192),("text",4,88),("icon",152,192)]:
                if n%2:left,right=192-right,192-left
                err=sum(ImageStat.Stat(diff.crop((x+left,y,x+right,y+h))).mean)/3
                rows.append([n,state or "rest",i,key,round(err,3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","state","index","region","mae"])
    writer.writerows(rows)
for key in ["field","text","icon"]:
    group=[r for r in rows if r[3]==key]
    print(key,len(group),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
assert len(rows)==456 and all(r[-1]<10 for r in rows)

opened=Image.new("RGB",(864,176),"white")
for n in range(4):
    popup=Image.open(d/f"native-{n}-popup.png").convert("RGB")
    opened.paste(popup.crop((0,0,216,176)),(216*n,0))
    # End must scroll the last row into view and highlight it.
    assert popup.getpixel((110,129))!=popup.getpixel((110,100))
opened.save(d/"opened.png")
