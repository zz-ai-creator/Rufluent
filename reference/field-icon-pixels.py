"""Measure the complete validation glyph rectangle at each device scale."""
from pathlib import Path
import os, math, sys, json
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"reference"))
from hidden_viewer import run_hidden
out = root/".local/field-icon-pixels"
scores = []
for dpi in (100,125,150,175,200):
    scale = dpi/100
    os.environ["SLINT_SCALE_FACTOR"] = str(scale)
    os.environ["SLINT_BACKEND"] = "winit-skia-software"
    target = out/f"native-{dpi}.rgba"
    run_hidden(root/".local/text-cargo/debug/field-icon-dpi.exe",target)
    custom = out/f"path-{dpi}.rgba"
    path = ET.parse(root/"icons/fluent/Warning12Filled.svg").getroot()[0].attrib["d"]
    run_hidden(root/".local/text-cargo/debug/field-icon-dpi.exe",custom,path)
    path_pixels = np.fromfile(custom,dtype=np.uint8).reshape(round(432*scale),round(768*scale),4)
    expected = np.asarray(Image.open(out/f"{dpi}.png").convert("RGB"),dtype=float)
    pixels = Image.frombytes("RGBA",(round(768*scale),round(432*scale)),target.read_bytes())
    pixels.save(out/f"native-{dpi}.png")
    actual = np.asarray(pixels.convert("RGB"),dtype=float)
    assert expected.shape == actual.shape == (round(432*scale),round(768*scale),3)
    boxes = json.loads((out/f"{dpi}.json").read_text())
    for index,box in enumerate(boxes):
        theme, col = divmod(index,12)
        rtl, variant = divmod(col,6)
        if variant==5:
            assert box is None
            x,y = 64*col+4,theme*48+24
            width,height = 56,24
        else:
            assert box and box["width"]==12 and box["height"]==12,box
            x,y,width,height = [box[k] for k in ("x","y","width","height")]
        area = np.s_[math.floor(y*scale):math.ceil((y+height)*scale),math.floor(x*scale):math.ceil((x+width)*scale)]
        a,b = expected[area],actual[area]
        if variant == 3:
            path_mae = float(np.abs(a-path_pixels[area][:,:,:3]).mean())
            scores.append(dict(dpi=dpi,theme=theme,rtl=rtl,variant=6,mae=round(path_mae,3)))
        mae = float(np.abs(a-b).mean())
        scores.append(dict(dpi=dpi,theme=theme,rtl=rtl,variant=variant,mae=round(mae,3)))
    print(dpi, [round(max(s["mae"] for s in scores if s["dpi"]==dpi and s["variant"]==v),2) for v in range(7)])
(out/"scores.json").write_text(json.dumps(scores,indent=2),encoding="utf8")
print(len(scores),"regions",sum(r["mae"]>=10 for r in scores),"above threshold",max(scores,key=lambda r:r["mae"]))
assert len(scores)==630 and max(r["mae"] for r in scores)<10
