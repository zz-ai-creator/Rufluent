"""Compare complete Fluent button crops for the requested layout and state."""
import json
import os
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "reference"))
from hidden_viewer import run_hidden

folder = root / ".local/compound-button"
subprocess.run(["node", "reference/compound-button.cjs",*sys.argv[1:]], cwd=root, check=True, timeout=40)
subprocess.run([sys.executable,"-I","tools/windows-lcd.py"],cwd=root,check=True)
subprocess.run(["cargo","build","--locked","--bin","compound-button","--manifest-path",
                "verify/text-lcd/Cargo.toml","--target-dir",".local/text-cargo"],cwd=root,check=True,timeout=180)
os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
for percent in (100,125,150):
    (folder/f"native-{percent}.rgba").unlink(missing_ok=True)
run_hidden(root/".local/text-cargo/debug/compound-button.exe",folder)
scores = {}
for percent in (100,125,150):
    scale = percent/100
    a = Image.open(folder/f"react-{percent}.png").convert("RGB")
    assert a.size == (1260*scale,2160*scale)
    b = Image.frombytes("RGBA",a.size,(folder/f"native-{percent}.rgba").read_bytes()).convert("RGB")
    b.save(folder/f"native-{percent}.png")
    diff = ImageChops.difference(a,b)
    masks = [image.convert("L").point(lambda v: 255 if v < 246 else 0) for image in (a,b)]
    edges = []
    rows = []
    for i,(width,height) in enumerate(json.loads((folder/f"boxes-{percent}.json").read_text())):
        x,y = 8+180*(i%7),8+120*(i//7)
        # Check both sides of the React crop for missing or overflowing borders.
        cell = tuple(round(v*scale) for v in (x-8,y-8,x+172,y+112))
        expected,actual = [mask.crop(cell).getbbox() for mask in masks]
        assert expected and actual, (percent,i,expected,actual)
        edges.append(max(abs(v-w) for v,w in zip(expected,actual)))
        region = diff.crop(tuple(round(v*scale) for v in (x,y,x+width,y+height)))
        rows.append(sum(ImageStat.Stat(region).mean)/3)
    assert max(edges)<=1, (percent,edges.index(max(edges)),max(edges))
    print(percent, "maximum edge displacement in physical pixels", max(edges))
    scores[percent] = rows
    print(percent, len(rows), "button crops, worst", max(rows), "over budget", sum(s>=10 for s in rows))
(folder/"scores.json").write_text(json.dumps(scores),encoding="utf8")
assert all(len(rows)==120 and max(rows)<10 for rows in scores.values())
