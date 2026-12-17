"""Compare each wrapped line against the locked Chromium rendering."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

d = Path(__file__).resolve().parents[1]/".local/rating-display"
images = {rtl: Image.open(d/f"wrap-{str(rtl).lower()}.png").convert("RGB") for rtl in (True,False)}
rows = json.loads((d/"wrap.json").read_text(encoding="utf8"))
assert len(rows)==80
scores = []
for i,row in enumerate(rows):
    x,y = row["i"]%5*256,row["i"]//5*256
    ref = images[row["rtl"]].crop((x,y,x+256,y+256))
    actual = Image.frombytes("RGBA",(256,256),(d/f"wrap-{i}.rgba").read_bytes()).convert("RGB")
    diff = ImageChops.difference(ref,actual)
    for slot,(left,top,width,height,leading) in enumerate(row["boxes"]):
        assert height%leading==0 and top+height<=248
        for line in range(int(height/leading)):
            y0 = int(8+top+leading*line)
            strip = (8,y0,8+row["style"]["width"],y0+leading)
            masks = [ImageChops.invert(im.crop(strip)).convert("L") for im in (ref,actual)]
            assert all(m.getbbox() for m in masks),(i,slot,line)
            l,_,r,_ = ImageChops.lighter(*masks).getbbox()
            mae = sum(ImageStat.Stat(diff.crop((8+l,y0,8+r,y0+leading))).mean)/3
            scores.append((mae,i,slot,line))
print(len(scores),"lines",sum(s[0]>=10 for s in scores),"over threshold")
assert len(scores)==276
print([(round(m,3),i,s,l) for m,i,s,l in sorted(scores,reverse=True)[:5]])
assert max(scores)[0]<10
