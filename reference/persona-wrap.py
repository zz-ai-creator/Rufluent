from pathlib import Path
from PIL import Image, ImageStat, ImageChops, ImageDraw
import json,csv,math
d=Path(__file__).resolve().parents[1]/".local/persona-wrap"
rows=[]
proof=Image.new("RGB",(1400,1046),"white")
cases=[0,7]
for case in json.loads((d/"tests.json").read_text(encoding="utf-8")):
    n=case["id"]
    pair=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert all(im.size==(1040,1020) for im in pair)
    heights=json.loads((d/f"{n}-height.json").read_text(encoding="utf-8"))
    for i,h in enumerate(heights):
        x=[6,166,350,558,786][i//4]-4
        y=8+230*(i%4)+h
        assert pair[1].getpixel((x,y))==(250,0,202),(n,i,h)
        pair[1].paste(pair[1].getpixel((0,0)),(x,y,x+2,y+1))
    if n in cases:
        j=cases.index(n)
        for i,im in enumerate(pair):
            x=(j*2+i)*350
            proof.paste(im.crop((0,0,350,1020)),(x,24))
            ImageDraw.Draw(proof).text((x+5,5),["React v9","Slint"][i],fill="black")
    control=Image.open(d/f"gray-{n}.png").convert("RGB")
    alt=ImageChops.difference(control,pair[1])
    diff=ImageChops.difference(*pair)
    gray=ImageChops.difference(*(im.convert("L") for im in pair))
    for i,slots in enumerate(json.loads((d/f"{n}.json").read_text(encoding="utf-8"))):
        for key,x,y,w,h in slots:
            crop=diff.crop((int(x),int(y),math.ceil(x+w),math.ceil(y+h)))
            err=sum(ImageStat.Stat(crop).mean)/3
            lum=ImageStat.Stat(gray.crop((int(x),int(y),math.ceil(x+w),math.ceil(y+h)))).mean[0]
            control_err=sum(ImageStat.Stat(alt.crop((int(x),int(y),math.ceil(x+w),math.ceil(y+h)))).mean)/3
            rows.append([n,i,key,round(lum,3),round(control_err,3),round(err,3)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","item","slot","luma","grayscaleChrome","mae"])
    writer.writerows(rows)
for key in sorted(set(r[2] for r in rows)):
    group=[r for r in rows if r[2]==key]
    print(key,len(group),round(sum(r[-1] for r in group)/len(group),2),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
print("Control max",max(r[-2] for r in rows))
assert len(rows)==800 and all(r[-1]<10 for r in rows)
