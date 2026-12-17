from pathlib import Path
from PIL import Image, ImageStat, ImageChops, ImageDraw
import json,csv,math,sys
scoped="--themes" in sys.argv
d=Path(__file__).resolve().parents[1]/(".local/persona-themes" if scoped else ".local/persona")
out=d
for profile in ("text-lcd","text-control"):
    if "--"+profile in sys.argv:
        assert scoped
        out=d.parent/profile/"persona"
rows=[]
proof=Image.new("RGB",(1248,4*186),"white")
cases=[5,29,49,69] if scoped else [3,6,25,28]
manifest=json.loads((d/"tests.json").read_text(encoding="utf-8"))
if scoped:
    from itertools import product
    assert len(manifest)==72 and {c["id"] for c in manifest}==set(range(72))
    assert {(c["scheme"],c["rtl"],c["compact"],c["lines"]) for c in manifest} == set(
        product(range(9),(False,True),(False,True),(1,4)))
for case in manifest:
    n=case["id"]
    pair=[Image.open((out if prefix else d)/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert all(im.size==(1248,960) for im in pair)
    if n in cases:
        j=cases.index(n)
        for i,im in enumerate(pair):
            y=[0,160,320,480][j]
            for k,x in enumerate([0,416,1040]):
                proof.paste(im.crop((x,y,x+208,y+160)),(624*i+208*k,186*j+22))
            ImageDraw.Draw(proof).text((6+624*i,186*j+3),["React v9","Slint"][i],fill="black")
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
proof.save(out/"proof.png")
with (out/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","item","slot","luma","grayscaleChrome","mae"])
    writer.writerows(rows)
for key in sorted(set(r[2] for r in rows)):
    group=[r for r in rows if r[2]==key]
    print(key,len(group),round(sum(r[-1] for r in group)/len(group),2),max(group,key=lambda r:r[-1]),sum(r[-1]>=10 for r in group))
media=[r for r in rows if r[2] in ("avatar","presence")]
assert len(media)==(2592 if scoped else 1152)
assert all(r[-1]<10 for r in media),max(media,key=lambda r:r[-1])
print("Control max",max(r[-2] for r in rows))
assert len(rows)==(9072 if scoped else 4032) and all(r[-1]<10 for r in rows)
