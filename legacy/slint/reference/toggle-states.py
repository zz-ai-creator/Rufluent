from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import csv, json, sys
kind=sys.argv[1]
root=Path(__file__).resolve().parents[1]/".local"/(kind+"-states")
rows=[]
tests=json.loads((root/"tests.json").read_text(encoding="utf8"))
assert len(tests)==18
for c in tests:
    i=c["id"]
    for frame in c["frames"]:
        n,name=frame["index"],frame["name"]
        a,b=[Image.open(root/f"{engine}-{i}-{name}.png").convert("RGB") for engine in ("react","native")]
        assert a.size==b.size
        diff=ImageChops.difference(a,b)
        for slot,(x,y,w,h) in zip(["indicator","label","root"],[*c["boxes"][n],c["roots"][n]]):
            if slot=="root": x,y,w,h=x-2,y-2,w+4,h+4
            crop=diff.crop((x,y,x+w,y+h))
            rows.append([i,name,slot,round(sum(ImageStat.Stat(crop).mean)/3,3)])
with (root/"scores.csv").open("w",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["case","frame","region","mae"])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==(648 if kind=="checkbox" else 432)
assert max(r[-1] for r in rows)<10
