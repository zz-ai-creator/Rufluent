from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,math,sys
name=sys.argv[1]
plain=name=="tags"
d=Path(__file__).resolve().parents[1]/".local"/(name+"-themes")
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert {(c["scheme"],c["rtl"],c["circular"]) for c in cases}=={(s,r,t) for s in range(9) for r in [True,False] for t in [True,False]}
size=(960,504) if plain else (1120,432)
samples=[12,33]
proof=Image.new("RGB",tuple(v*2 for v in size))
rows=[]
for c in cases:
    n=c["id"]
    pair=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ["","native-"]]
    assert all(im.size==size for im in pair)
    if n in samples:
        for i,im in enumerate(pair):proof.paste(im,(size[0]*i,size[1]*samples.index(n)))
    diff=ImageChops.difference(*pair)
    for i,(x,y,w,h,kind) in enumerate(json.loads((d/f"{n}.json").read_text(encoding="utf-8"))):
        crop=diff.crop((int(x)-1,int(y)-1,math.ceil(x+w)+1,math.ceil(y+h)+1))
        rows.append([n,c["scheme"],c["rtl"],c["circular"],i,kind,round(sum(ImageStat.Stat(crop).mean)/3,4)])
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    writer=csv.writer(f)
    writer.writerow(["case","scheme","rtl","circular","index","kind","mae"])
    writer.writerows(rows)
print(len(rows),sum(r[-1]>=10 for r in rows),sorted(rows,key=lambda r:-r[-1])[:3])
assert len(rows)==36*(76 if plain else 135) and all(r[-1]<10 for r in rows)
