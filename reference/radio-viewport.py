from pathlib import Path
import json, os, math
from PIL import Image, ImageChops, ImageStat

scale = float(os.getenv("SLINT_SCALE_FACTOR","1"))
def px(x):
    return math.floor(x*scale+0.5)
directory = Path(__file__).resolve().parents[1] / (".local/radio-viewport" + ("" if scale==1 else f"-{px(100)}"))
mismatches=[]
scanlines=[]
scores = []
for count in [257, 4097]:
    baseline = json.loads((directory / f"react-{count}.json").read_text(encoding="utf8"))
    assert len(baseline) == 34
    for rtl in ["false", "true"]:
        rows = (directory / f"{count}-{rtl}.txt").read_text(encoding="utf8").splitlines()
        assert len(rows) == 17
        times = []
        for step, row in enumerate(rows):
            i = step + (17 if rtl == "true" else 0)
            expected = baseline[i]
            index, checked, top, height, ring, elapsed = row.split("|")
            times.append(float(elapsed))
            state = (int(index), checked, int(top), int(height), int(index)*32-int(top))
            assert state == tuple(expected[k] for k in ["index","checked","top","height","y"]), (count,i,state,expected)
            ref = Image.open(directory / f"react-{count}-{i}.png").convert("RGB")
            assert ref.size == (px(240),px(160))
            native = Image.frombytes("RGBA",ref.size,(directory / f"{count}-{i}.rgba").read_bytes()).convert("RGB")
            # Sample each vertical focus stroke away from corners and glyphs.
            def stroke(image):
                y = px(expected["y"] + 5)
                if not 0 <= y < image.height: return []
                return [x for x in range(ref.width) if max(image.getpixel((x,y))) < 128]
            assert ring == str(expected["ring"]).lower(), (count,i,ring,expected)
            if expected["ring"] and 0 <= expected["y"] < 155:
                assert len(stroke(ref)) > 0
            if expected["ring"] and 0 <= expected["y"] < 155:
                line_y=px(expected["y"] + 5)
                sample=(0,line_y,ref.width,line_y+1)
                a,b=ref.crop(sample),native.crop(sample)
                # Compare the entire raw scanline as well as its binary mask.
                raw_delta=max(channel[1] for channel in ImageChops.difference(a,b).getextrema())
                footprint=lambda im: [x for x in range(im.width) if im.getpixel((x,0))!=(255,255,255)]
                scanlines.append((raw_delta,footprint(a)==footprint(b),count,i))
            if stroke(native)!=stroke(ref):
                mismatches.append((count,i,stroke(ref),stroke(native)))
            diff = ImageChops.difference(ref,native)
            for y in range(-int(top)%32-32,160,32):
                if min(160,y+32)<=max(0,y):
                    continue
                for start,end in [(0,32),(32,112)]:
                    x,right = (240-end,240-start) if rtl=="true" else (start,end)
                    region = diff.crop(tuple(map(px,(x,max(0,y),right,min(160,y+32)))))
                    scores.append((sum(ImageStat.Stat(region).mean)/3,count,i,y,start))
        print(count,rtl,"first ms",times[0],"next max ms",max(times[1:]))
print(len(scores),"regions",sum(s[0]>=10 for s in scores),"failed",sorted(scores,reverse=True)[:5])
print(len(scanlines),"scanlines, maximum channel delta",max(s[0] for s in scanlines),
      "coverage mismatches",sum(not s[1] for s in scanlines))
print(len(mismatches),"stroke mismatches",mismatches[:2])
assert len(scanlines) == 36 and len(scores) == 736
assert all(s[0]<10 for s in scores)
assert all(covered and delta <= 1 for delta,covered,_,_ in scanlines)
# Retain the exact integer-scale mask gate. A fractional edge can land
# either side of 127.5, so require identical coverage and inspect all RGB
# values there. A mask difference anywhere else is still an error.
if scale.is_integer() or os.getenv("RUFLUENT_STRICT_MASK")=="1":
    assert not mismatches
else:
    for count,i,_,_ in mismatches:
        assert any((c,j)==(count,i) and delta==1 for delta,_,c,j in scanlines)
