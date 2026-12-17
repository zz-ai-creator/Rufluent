import csv,json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
root=Path(__file__).resolve().parents[1]/".local/switch"
rows=[]
for case in json.loads((root/"tests.json").read_text(encoding="utf8")):
    i=case["id"]
    key=f"{case['scheme']}-{int(case['wide'])}-{int(case['rtl'])}"
    native=Image.frombytes("RGBA",(640,384),(root/f"{key}.rgba").read_bytes()).convert("RGB")
    native.save(root/f"native-{i}.png")
    frames=[Image.open(root/f"react-{i}.png").convert("RGB"),native]
    assert frames[0].size==frames[1].size==(640,384)
    diff=ImageChops.difference(*frames)
    for n,boxes in enumerate(case["boxes"]):
        for slot,(x,y,w,h) in enumerate(boxes):
            region=diff.crop((x,y,x+w,y+h))
            rows.append([i,n,slot,round(sum(ImageStat.Stat(region).mean)/3,3)])
with (root/"scores.csv").open("w",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["id","index","slot","mae"])
    writer.writerows(rows)
for slot in (0,1):
    group=[r for r in rows if r[2]==slot]
    print(len(group),sum(r[-1]>=10 for r in group),sorted(group,key=lambda r:-r[-1])[:4])
assert len(rows)==1728 and all(r[-1]<10 for r in rows)
