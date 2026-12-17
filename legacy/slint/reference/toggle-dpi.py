import csv,json,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
percent=int(sys.argv[1])
d=Path(__file__).resolve().parents[1]/".local"/f"toggle-dpi-{percent}"
rows=[]
for c in json.loads((d/"tests.json").read_text(encoding="utf8")):
    i=c["id"]
    a,b=[Image.open(d/f"{engine}-{i}.png").convert("RGB") for engine in ("react","native")]
    assert a.size==b.size==(c["width"]*percent/100,c["height"]*percent/100),(i,a.size,b.size)
    diff=ImageChops.difference(a,b)
    for n,boxes in enumerate(c["boxes"]):
        for slot,bounds in boxes.items():
            region=diff.crop(bounds)
            rows.append([i,c["kind"],n,slot,round(sum(ImageStat.Stat(region).mean)/3,3)])
with (d/"scores.csv").open("w",newline="",encoding="utf8") as f:
    w=csv.writer(f)
    w.writerow(["case","kind","item","slot","mae"])
    w.writerows(rows)
for slot in ("root","indicator","label","mark"):
    part=[r for r in rows if r[3]==slot]
    print(slot,len(part),sum(r[-1]>=10 for r in part),max(part,key=lambda r:r[-1]))
assert len(rows)==5148 and max(r[-1] for r in rows)<10
