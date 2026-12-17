"""Measure visible ink relative to each field's frame in the size capture."""
import json
from pathlib import Path
from PIL import Image, ImageChops
from evidence import digest

root = Path(".local/m10/variants")
ref = Path("catalog/react-variants.json")
sizes = Path("catalog/field-sizes.json")
sources = [ref,sizes,Path("tools/field_ink.py"), Path("catalog/field-boxes.json"),
           Path("tools/reference/field-boxes.cjs")]
browser = json.loads(ref.read_text(encoding="utf8"))["results"]
native = json.loads(sizes.read_text(encoding="utf8"))["results"]
report = dict(sources={p.as_posix():digest(p) for p in sources},images={},results={})


def capture(path):
    report["images"][path.name] = digest(path)
    return Image.open(path).convert("RGB")


def ink(image,box,scale):
    x,y,w,h = [round(box[k]*scale) for k in ("x","y","width","height")]
    # Limit the search to the text half to exclude the Select chevron.
    margin = 2*scale
    crop = image.crop((x+margin,y+margin,x+w//2,y+h-margin))
    background = Image.new("RGB",crop.size,image.getpixel((x+w//2,y+h//2)))
    mask = ImageChops.difference(crop,background).convert("L").point(lambda v: 255 if v>32 else 0)
    bounds = mask.getbbox()
    if not bounds:
        raise ValueError("No text ink")
    return [(n+margin)/scale for n in bounds]


for theme in ("light","dark"):
    for scale in (1,2):
        prefix = f"{theme}-{scale}"
        image = capture(root/f"{prefix}-Fields-sizes.png")
        # The example stacks the measured heights with 16px gaps and outer padding.
        y = 16
        for name in ("smallPlain","mediumPlain","largePlain","invalid"):
            key = f"{prefix}-{name}"
            path = root/(key+".png")
            if digest(path) != browser[key]["image"]:
                raise ValueError("Stale reference")
            web = capture(path)
            for box in browser[key]["geometry"][1:]:
                case = key+"-"+box["tag"]
                w,h = native[case]["actual"]
                actual = dict(x=16,y=y,width=w,height=h)
                a,b = ink(web,box,scale),ink(image,actual,scale)
                report["results"][case] = dict(react=a,native=b,startDelta=b[0]-a[0],
                                                topDelta=b[1]-a[1],bottomDelta=b[3]-a[3])
                y += h+16
        if y*scale > image.height or image.size != (360*scale,440*scale):
            raise ValueError("Unexpected field stack")
Path("catalog/field-ink.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
for key,row in report["results"].items():
    if key.startswith("light-1"):
        print(key,row["react"],row["native"])
