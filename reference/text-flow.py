from PIL import Image, ImageChops
from pathlib import Path
import json, sys
mode = sys.argv[1] if len(sys.argv)>1 else "native"

cases = json.loads(Path("cases.json").read_text(encoding="utf-8"))
if mode == "window":
    raw = Path(sys.argv[2]).read_bytes()
    assert len(raw) == 996*1664*4
    Image.frombytes("RGBA", (996,1664), raw).convert("RGB").save("window.png")
chrome, native = [Image.open(f+".png").convert("RGB") for f in ("chrome",mode)]
assert chrome.size == native.size == (996,1664)
for i,c in enumerate(cases):
    x,y = i%6*166,i//6*104
    marker = ImageChops.invert(native.crop((x+162,y,x+163,y+104))).getbbox()
    c["actual"] = marker[1] if marker else None
    c["lines"] = []
    for top in range(y,y+c["height"],20):
        box = (x,top,x+160,top+20)
        a,b = [ImageChops.invert(im.crop(box)).getbbox() for im in (chrome,native)]
        c["lines"].append([a,b])
    c["ok"] = c["height"] == c["actual"] and all(a and b and max(abs(a[k]-b[k]) for k in (0,2))<=1 for a,b in c["lines"])
Path("report.json" if mode == "native" else mode+"-report.json").write_text(json.dumps(cases,ensure_ascii=False), encoding="utf-8")
bad=[c for c in cases if not c["ok"]]
print(mode,len(cases),"height errors",sum(c["height"]!=c["actual"] for c in cases),"line errors",len(bad),bad[:1])
assert len(cases)==96 and not bad
if mode in ("dynamic","rust","window"):
    static = Image.open("native.png").convert("RGB")
    assert static.size == native.size and ImageChops.difference(static, native).getbbox() is None
