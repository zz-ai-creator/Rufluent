import csv,json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
root=Path(__file__).resolve().parents[1]/".local/toggle-wrap"
rows=[]
for case in json.loads((root/"tests.json").read_text(encoding="utf8")):
    i=case["id"]
    frames=[Image.open(root/f"{engine}-{i}.png").convert("RGB") for engine in ("react","native")]
    assert frames[0].size==frames[1].size==(800,560)
    diff=ImageChops.difference(*frames)
    for n,boxes in enumerate(case["boxes"]):
        for slot,(x,y,w,h) in enumerate(boxes):
            region=diff.crop((x,y,x+w,y+h))
            rows.append([i,n,slot,round(sum(ImageStat.Stat(region).mean)/3,3)])
with (root/"scores.csv").open("w",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["id","index","slot","mae"])
    writer.writerows(rows)
for slot in (0,1,2,3):
    group=[r for r in rows if r[2]==slot]
    print(len(group),sum(r[-1]>=10 for r in group),sorted(group,key=lambda r:-r[-1])[:4])
assert len(rows)==1260 and all(r[-1]<10 for r in rows)
