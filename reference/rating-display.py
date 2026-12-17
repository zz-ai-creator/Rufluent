from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import json,sys

d = Path(__file__).resolve().parents[1]/".local/rating-display"
tests = json.loads((d/"tests.json").read_text(encoding="utf8"))
prefix = "rgb-" if "--rgb" in sys.argv else "fractional-" if "--fractional" in sys.argv else ""
reference = d/"grayscale" if "--grayscale" in sys.argv else d
assert tests == json.loads((reference/"tests.json").read_text(encoding="utf8"))
scores = []
bounds = []
for case in tests["cases"]:
    n = case["id"]
    ref = Image.open(reference/f"{n}.png").convert("RGB")
    actual = Image.frombytes("RGBA",ref.size,(d/f"{prefix}{n}.rgba").read_bytes()).convert("RGB")
    if "--compare-client" in sys.argv:
        client=Image.open(d/f"native-{n}.png").convert("RGB")
        assert client.tobytes()==actual.tobytes(),f"RGB client/snapshot mismatch {n}"
    if "--lcd" in sys.argv:
        actual = Image.open(d/f"native-{n}.png").convert("RGB")
    assert actual.size==ref.size==(336,496)
    if case["rtl"]:
        ref,actual = [im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for im in (ref,actual)]
    diff = ImageChops.difference(ref,actual)
    for i,row in enumerate(tests["fixtures"]):
        x,y = 8+(16 if row.get("compact") else 80),12+32*i
        def check(box,kind):
            score = sum(ImageStat.Stat(diff.crop(box)).mean)/3
            if kind=="text":
                # The best RGB L1 approximation by one gray is the channel median.
                # Its summed absolute error is exactly max(channel)-min(channel).
                r,g,b=ref.crop(box).split()
                high=ImageChops.lighter(r,ImageChops.lighter(g,b))
                low=ImageChops.darker(r,ImageChops.darker(g,b))
                bounds.append(ImageStat.Stat(ImageChops.difference(high,low)).mean[0]/3)
            scores.append((score,n,i,kind))
        check((8,y,x,y+16),"stars")
        boxes = [ImageChops.difference(im.crop((x,y,328,y+16)),Image.new("RGB",(328-x,16),"white")).getbbox() for im in (ref,actual)]
        if not any(boxes):continue
        assert all(boxes),(n,i,boxes)
        check((x,y,x+max(b[2] for b in boxes),y+16),"text")
print(len(scores),"regions",sum(v[0]>=10 for v in scores),"over threshold")
print("grayscale lower bound >=10:",sum(x>=10 for x in bounds),"max",round(max(bounds),4))
if "--grayscale" in sys.argv:
    assert max(bounds)==0
print([(round(v,4),n,i,k) for v,n,i,k in sorted(scores,reverse=True)[:5]])
assert len(scores)==406 and max(scores)[0]<10
