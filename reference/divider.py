from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageDraw
import csv,json,math
d=Path(__file__).resolve().parents[1]/".local/divider"
proof=Image.new("RGB",(1920,1330),"white")
rows=[]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n,s=case["id"],case["scale"]
    pair=[Image.open(d/f"{p}{n}.png").convert("RGB") for p in ["","native-"]]
    assert all(im.size==(960*s,640*s) for im in pair),[n,pair[1].size]
    if n in [0,7]:
        for i,im in enumerate(pair):
            y=665*(n//7)
            proof.paste(im,(960*i,y+24))
            ImageDraw.Draw(proof).text((960*i+10,y+5),["React v9","Slint"][i],fill="black")
    diff=ImageChops.difference(*pair)
    for i,r in enumerate(json.loads((d/f"{n}.json").read_text(encoding="utf-8"))):
        x,y,w,h=[r[k] for k in ["x","y","width","height"]]
        vert=r["orientation"]=="vertical"
        box=tuple(math.floor(v+.5) for v in (x,y,x+w,y+h))
        err=sum(ImageStat.Stat(diff.crop(box)).mean)/3
        lines=[]
        for im in pair:
            tile=im.crop(box)
            if vert:tile=tile.transpose(Image.Transpose.TRANSPOSE)
            pts=set()
            bg=im.getpixel((0,0))
            ink=tuple(r["stroke"])
            pixels=tile.load()
            mid=tile.height//2
            band=range(mid-3,mid+4)
            for a in range(tile.width):
                if "box" in r:
                    b=r["box"]
                    start=(b[int(vert)]-(y if vert else x))
                    if start-3*s<a<start+b[2+int(vert)]+3*s:continue
                for t in band:
                    c=pixels[a,t]
                    if c==ink:pts.add((a,t))
                    else:assert c==bg,(n,i,a,t,c)
            assert len({t for _,t in pts})==int(s),(n,i)
            lines.append(pts)
        assert lines[0],(n,i)
        assert {t for _,t in lines[0]}=={t for _,t in lines[1]},(n,i)
        if i%4 in (0,3):assert lines[0]==lines[1],(n,i)
        delta=len(lines[0]^lines[1])
        rows.append([n,i,s,round(err,4),delta,len(lines[0]),len(lines[1])])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","item","scale","mae","pixelDelta","react","slint"])
    writer.writerows(rows)
for scale in [1,1.25,1.5,1.75,2]:
    group=[r for r in rows if r[2]==scale]
    print(scale,len(group),sum(r[4]==0 for r in group),max(group,key=lambda r:r[4]),max(r[3] for r in group))
assert len(rows)==3840 and all(r[3]<10 and r[4]<=4 for r in rows)
