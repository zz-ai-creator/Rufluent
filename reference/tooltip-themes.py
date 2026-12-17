import csv,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path(__file__).resolve().parents[1]/".local/tooltip-themes"
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
boxes=json.loads((d/"boxes.json").read_text(encoding="utf-8"))
assert len(cases)==len(boxes)==144
assert {(c["cfg"]["scheme"],c["cfg"]["side"],c["cfg"]["rtl"],c["cfg"]["inverted"]) for c in cases}=={
    (scheme,side,rtl,inverted) for scheme in range(9) for side in ("above","below-end","before","after")
    for rtl in (True,False) for inverted in (True,False)}
rows=[]
samples=[0,1,26,55,96,102,112,122]
proof=Image.new("RGB",(1000,len(samples)*134))
for case in cases:
    n=case["id"]
    c=case["cfg"]
    x,y,w,h,side=case["box"]
    coords=boxes[n]
    assert len(coords)==4
    error=max(abs(a-b) for a,b in zip(coords,[x,y,w,h]))
    x,y,w,h=map(round,(x,y,w,h))
    a,b=[Image.open(d/f"{prefix}{n}.png").convert("RGB") for prefix in ("","native-")]
    assert a.size==b.size==(500,240)
    if n in samples:
        top=min(106,max(0,y-48))
        for k,im in enumerate((a,b)):proof.paste(im.crop((0,top,500,top+134)),(500*k,samples.index(n)*134))
    diff=ImageChops.difference(a,b)
    def check(name,box):
        mae=sum(ImageStat.Stat(diff.crop(box)).mean)/3
        rows.append([n,c["scheme"],c["side"],c["rtl"],c["inverted"],name,error,round(mae,4)])
    check("surface",(x,y,x+w,y+h))
    check("text",(x+10,y+4,x+w-10,y+h-6))
    check("shadow",(x-16,y-16,x+w+16,y+h+20))
    if c["arrow"]:
        if side.startswith(("top","bottom")):
            edge=y+h if side.startswith("top") else y
            check("arrow",(242,edge-6,258,edge+6))
        else:
            edge=x+w if side.startswith("left") else x
            check("arrow",(edge-6,y+h//2-8,edge+6,y+h//2+8))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","scheme","side","rtl","inverted","region","max_px","mae"]);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 or r[-2]>1 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert len(rows)==540 and all(r[-1]<10 and r[-2]<=1 for r in rows)
