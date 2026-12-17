import csv,json
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
d=Path(__file__).resolve().parents[1]/".local/tooltip"
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
states=json.loads((d/"native.json").read_text(encoding="utf-8"))
assert len(cases)==48 and len(states)==sum(len(c["steps"]) for c in cases)==128
rows=[]
samples=[0,1,7,9,14,17,21,23]
proof=Image.new("RGB",(1000,len(samples)*134))
for c in cases:
    n=c["id"]
    for j,s in enumerate(c["steps"]):
        state=states.pop(0)
        if not s["box"]:
            assert state=="Tip/hidden"
            continue
        x,y,w,h,side=s["box"]
        w=round(w)
        coords=list(map(int,state.split("/")[1:]))
        error=max(abs(a-b) for a,b in zip(coords,[x,y,w,h]))
        a,b=[Image.open(d/f"{prefix}{n}-{j}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(500,240)
        if j==1 and n in samples:
            top=min(106,max(0,y-48))
            for k,im in enumerate((a,b)):proof.paste(im.crop((0,top,500,top+134)),(500*k,samples.index(n)*134))
        diff=ImageChops.difference(a,b)
        def check(name,box):
            mae=sum(ImageStat.Stat(diff.crop(box)).mean)/3
            rows.append([n,j,name,error,round(mae,4)])
        check("surface",(x,y,x+w,y+h))
        check("text",(x+10,y+4,x+w-10,y+h-6))
        check("shadow",(x-16,y-16,x+w+16,y+h+20))
        if c["arrow"]:
            if side.startswith(("top","bottom")):
                edge=y+h if side.startswith("top") else y
                check("arrow",(242,edge-6,258,edge+6))
            else:
                edge=x+w if side.startswith("left") else x
                check("arrow",(edge-6,112,edge+6,128))
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["case","step","region","max_px","mae"]);w.writerows(rows)
print(len(rows),sum(r[-1]>=10 or r[-2]>1 for r in rows),sorted(rows,key=lambda r:-r[-1])[:6])
assert rows and all(r[-1]<10 and r[-2]<=1 for r in rows)
