import json,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageStat,ImageFilter

kind,cols,stride=("switch",6,160) if "--switch" in sys.argv else ("checkbox",4,160)
d=Path(__file__).resolve().parents[1]/".local"/(kind+"-wrap")
scores=[]
failures=[]
for scheme in range(9):
    for lang in ["en-US","zh-CN","ja-JP","ko-KR"]:
        for direction in ["false","true"]:
            rtl=f"{lang}-{direction}-{scheme}"
            ref=Image.open(d/f"{rtl}.png").convert("RGB")
            actual=Image.frombytes("RGBA",ref.size,(d/f"{rtl}.rgba").read_bytes()).convert("RGB")
            background=0 if scheme==6 else 41 if scheme%2 else 255
            expected_bg={7:(247,245,252),8:(237,249,247)}.get(scheme,(background,)*3)
            assert ref.getpixel((0,0))==actual.getpixel((0,0))==expected_bg,rtl
            actual.save(d/f"{rtl}-native.png")
            diff=ImageChops.difference(ref,actual)
            rows=json.loads((d/f"{rtl}.json").read_text(encoding="utf8"))
            assert len(rows)==cols*3 and all(len(boxes)==4 for boxes in rows)
            for i,boxes in enumerate(rows):
                assert boxes[0][1]+boxes[0][3] <= (i//cols+1)*stride,(rtl,i,boxes)
                for k,(x,y,w,h) in enumerate(boxes):
                    rect=tuple(map(round,(x,y,x+w,y+h)))
                    scores.append((sum(ImageStat.Stat(diff.crop(rect)).mean)/3,rtl,i,k))
                cell=ref.width//cols
                tile=(i%cols*cell,i//cols*stride,i%cols*cell+cell,i//cols*stride+stride)
                def marker(im):
                    if scheme>=7:
                        x,y,w,h=boxes[3]
                        r,g,b=im.crop((round(x),round(y),round(x+w),round(y+h))).split()
                        # Exclude the 4px inline padding, which may include LCD
                        # fringes from the preceding letter. Full box MAE still applies.
                        a=0 if direction=="true" else 4
                        return g.crop((a,0,a+round(w-4),g.height)).point(lambda v:255 if v<190 else 0).getbbox()
                    if background!=255:
                        # In high contrast the required glyph is white like the text.
                        # Isolate it using the actual CSS inline box on both sides.
                        x,y,w,h=boxes[3]
                        region=im.crop((round(x),round(y),round(x+w),round(y+h)))
                        r,g,b=region.split()
                        return ImageChops.darker(r,ImageChops.darker(g,b)).point(
                            lambda v:255 if v>background+35 else 0).getbbox()
                    r,g,b=im.crop(tile).split()
                    # Exclude subpixel fringes on neutral text while retaining the red glyph.
                    contrast=ImageChops.subtract(r,g)
                    if kind=="checkbox":
                        return contrast.point(lambda v:255 if v>85 else 0).getbbox()
                    # Light theme red #d13438 on white cannot have R < 209.
                    core=contrast.point(lambda v:255 if v>110 else 0)
                    fringe=ImageChops.darker(contrast.point(lambda v:255 if v>60 else 0),
                                             r.point(lambda v:255 if v>=209 else 0))
                    return ImageChops.darker(core.filter(ImageFilter.MaxFilter(5)),fringe).getbbox()
                expected,observed=marker(ref),marker(actual)
                if not expected or not observed or max(abs(a-b) for a,b in zip(expected,observed))>1:
                    failures.append((rtl,i,expected,observed))
print(len(scores),"regions",sum(x[0]>=10 for x in scores),"over threshold",sorted(scores,reverse=True)[:4])
for lang in ["en-US","zh-CN","ja-JP","ko-KR"]:
    print(lang,"pixel failures",sum(s[0]>=10 and s[1].startswith(lang) for s in scores),"marker failures",sum(f[0].startswith(lang) for f in failures))
if failures:print(failures[:3])
assert len(scores)==96*cols*9 and max(scores)[0]<10 and not failures
