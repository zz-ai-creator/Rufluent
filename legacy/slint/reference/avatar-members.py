"""Compare Avatar group layouts and identity overrides with the locked Fluent React build."""
from pathlib import Path
import json
import os
import sys
import subprocess
from PIL import Image, ImageChops, ImageStat
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]
folder = root / ".local/avatar-members"
subprocess.run(["node","reference/avatar-members.cjs"],cwd=root,check=True,timeout=90)
subprocess.run([sys.executable,"-I","tools/windows-lcd.py"],cwd=root,check=True)
subprocess.run(["cargo","build","--locked","--bin","avatar-members","--manifest-path",
                "verify/text-lcd/Cargo.toml","--target-dir",".local/text-cargo"],cwd=root,check=True,timeout=180)
os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
for percent in (100,125,150):
    for index in range(7):
        (folder/f"native-{percent}-{index}.rgba").unlink(missing_ok=True)
run_hidden(root / ".local/text-cargo/debug/avatar-members.exe",folder)
results=[]
for scale in (1,1.25,1.5):
    for index in range(7):
        a=Image.open(folder/f"react-{scale}-{index}.png").convert("RGB")
        data=(folder/f"native-{int(scale*100)}-{index}.rgba").read_bytes()
        assert len(data)==a.width*a.height*4
        b=Image.frombytes("RGBA",a.size,data).convert("RGB")
        b.save(folder/f"native-{scale}-{index}.png")
        assert a.size==b.size==(768*scale,480*scale)
        diff=ImageChops.difference(a,b)
        scores=[]
        for case in json.loads((folder/f"cases-{scale}-{index}.json").read_text()):
            x,y,size,width=(case[k] for k in ("x","y","size","width"))
            assert 0 < width <= 232
            score=sum(ImageStat.Stat(diff.crop(tuple(round(v*scale) for v in (x,y,x+width,y+size)))).mean)/3
            results.append(dict(case,scale=scale,theme=index,mae=score))
            scores.append(score)
        assert len(scores)==18
        print(scale,index,round(max(scores),3))
(folder/"scores.json").write_text(json.dumps(results,indent=2),encoding="utf8")
worst=max(results,key=lambda case:case["mae"])
assert worst["mae"]<10,worst
