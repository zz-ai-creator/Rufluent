from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageStat
import csv,json,re
d=Path(__file__).resolve().parents[1]/".local/link"
proof=Image.new("RGB",(1440,870),"white")
rows=[]
for dark in [0,1]:
    cases=json.loads((d/f"{dark}-states.json").read_text(encoding="utf-8"))
    colorMap={kind+str(i):tuple(map(int,re.findall(r"\d+",rgb))) for i,kind,rgb,*_ in cases}
    for state in ["rest"]+[f"{kind}{i}" for i,kind,*_ in cases]:
        pair=[Image.open(d/f"{p}{dark}-{state}.png").convert("RGB") for p in ["","native-"]]
        if state=="rest":
            for k,im in enumerate(pair):
                proof.paste(im,(720*k,24+dark*288))
                ImageDraw.Draw(proof).text((720*k+10,4),["React v9","Slint"][k],fill="black")
        for i in (range(24) if state=="rest" else [int(re.search(r"\d+",state)[0])]):
            x,y=180*(i//6)+20,14+48*(i%6)
            cells=[im.crop((x-4,y-2,x+108,y+23)) for im in pair]
            err=sum(ImageStat.Stat(ImageChops.difference(*cells)).mean)/3
            def lines(cell):
                bg=cell.getpixel((0,0))
                return [j for j in range(17,23) if sum(cell.getpixel((a,j))!=bg for a in range(4,62))>44]
            a,b=map(lines,cells)
            if state in colorMap:
                colors=dict((rgb,count) for count,rgb in cells[1].getcolors(10000))
                assert colors.get(colorMap[state],0)>0,(dark,state,colorMap[state])
            rows.append([dark,state,i,round(err,3),a,b])
            if state in ["tab0","hover0","down0","tab4","hover6","down18"]:
                col=["tab0","hover0","down0","tab4","hover6","down18"].index(state)
                for k,cell in enumerate(cells):
                    proof.paste(cell,(720*k+120*col,650+dark*95))
                    ImageDraw.Draw(proof).text((720*k+120*col,623+dark*95),state,fill="black")
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["dark","state","index","mae","reactLines","nativeLines"]);w.writerows(rows)
bad=[r for r in rows if r[3]>=10 or r[4]!=r[5]]
print(len(rows),len(bad),bad[:10],max(rows,key=lambda r:r[3]))
assert len(rows)==82 and not bad
