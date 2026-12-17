import csv,json,math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
d=Path(__file__).resolve().parents[1]/".local/toaster-actions"
proof=Image.new("RGB",(720,176*8),"white")
rows=[]
steps=0
cases=json.loads((d/"tests.json").read_text(encoding="utf-8"))
assert len(cases)==len({(c["dark"],c["rtl"],c["trigger"],c["secondary"]) for c in cases})==16
for case in cases:
    n=case["id"]
    links=["Open"]
    if case["secondary"]:links.append("Undo")
    if case["trigger"]:links.insert(0,"Dismiss")
    reverse=(["Card"]+links)[::-1]
    expected=["Card"]+[reverse[i%len(reverse)] for i in range(4)]
    pos=links.index(expected[-1]) if expected[-1]!="Card" else -1
    for _ in range(4):
        pos=(pos+1)%len(links)
        expected.append(links[pos])
    while expected[-1]!="Open":
        pos=(pos+1)%len(links)
        expected.append(links[pos])
    expected+=["Open"]*(3 if n==0 else 2)+["origin"]
    assert [s["name"] for s in case["steps"]]==expected
    for i,step in enumerate(case["steps"]):
        steps+=1
        a,b=[Image.open(d/f"{prefix}{n}-{i}.png").convert("RGB") for prefix in ("","native-")]
        assert a.size==b.size==(1024,520)
        diff=abs(np.array(a,float)-np.array(b,float))
        if step["name"]=="origin":
            assert diff[:,330:700].max()==0
            continue
        for name,x,y,w,h in step["boxes"]:
            crop=diff[int(y)-2:math.ceil(y+h)+2,int(x)-1:math.ceil(x+w)+1]
            rows.append([n,i,step["key"],step["name"],name,round(float(crop.mean()),3)])
        edge=diff[30:157,364:660].copy()
        mask=np.ones(edge.shape[:2],bool)
        mask[2:-2,2:-2]=False
        rows.append([n,i,step["key"],step["name"],"outline",round(float(edge[mask].mean()),3)])
        if n in (0,12) and i<4:
            line=i+4*int(n==12)
            for k,im in enumerate((a,b)):
                proof.paste(im.crop((350,16,674,171)),(360*k+16,line*176+19))
                ImageDraw.Draw(proof).text((360*k+16,line*176+2),("React" if k==0 else "Slint")+"   "+step["key"]+"   "+step["name"],fill="black")
proof.save(d/"proof.png")
with (d/"scores.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["case","step","key","focus","region","mae"])
    w.writerows(rows)
print(steps,len(rows),sorted(rows,key=lambda r:-r[-1])[:5],sum(r[-1]>=10 for r in rows))
assert len(rows)==sum((len(c["steps"])-1)*(2+int(c["trigger"])+int(c["secondary"])) for c in cases)
assert max(r[-1] for r in rows)<10
