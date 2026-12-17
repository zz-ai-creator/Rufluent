import csv,json,os,math
percent=int(os.environ.get("VM_SLIDER_PERCENT",100))
scale=percent/100
from PIL import Image, ImageChops, ImageStat
from pathlib import Path
d=Path(__file__).resolve().parents[1]/(".local/slider"+(f"-{percent}" if percent!=100 else ""))
rows=[]
for c in json.loads((d/"tests.json").read_text(encoding="utf8")):
    i=c["id"]
    assert len(c["steps"])==196
    for name,thumbs in c["frames"].items():
        a,b=[Image.open(d/f"{e}-{i}-{name}.png").convert("RGB") for e in ("react","native")]
        assert a.size==b.size==(640*scale,336*scale)
        diff=ImageChops.difference(a,b)
        for n,(root,rail,_,_) in enumerate(c["boxes"]):
            for slot,(x,y,w,h) in zip(("root","rail","thumb"),(root,rail,thumbs[n])):
                margin=6 if slot=="root" and n>=8 else 0
                region=diff.crop(tuple(math.floor(v*scale+.5) for v in (x-margin,y,x+w+margin,y+h)))
                rows.append([i,name,n,slot,round(sum(ImageStat.Stat(region).mean)/3,3)])
with (d/"scores.csv").open("w",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["case","frame","slider","region","mae"])
    writer.writerows(rows)
for slot in ("root","rail","thumb"):
    part=[r for r in rows if r[3]==slot]
    print(slot,len(part),sum(r[-1]>=10 for r in part),sorted(part,key=lambda r:-r[-1])[:4])
assert len(rows)==5184 and max(r[-1] for r in rows)<10
