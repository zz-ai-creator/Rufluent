"""Compare native text and Persona snapshots on a private desktop."""
from pathlib import Path
import sys
import os
import subprocess
from PIL import Image, ImageChops
from hidden_viewer import run_hidden

repo = Path(__file__).resolve().parents[1]
folder = repo / ".local/text-live-hints"
subprocess.run(["node", "reference/text-live-hints.cjs"], cwd=repo, check=True)
subprocess.run([sys.executable,"-I","tools/windows-lcd.py"],cwd=repo,check=True)
subprocess.run(["cargo","build","--locked","--bin","text-live-hints","--manifest-path",
                "verify/text-lcd/Cargo.toml","--target-dir",".local/text-cargo"],cwd=repo,check=True,timeout=210)
os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
for percent in (100,125,150):
    for mode in ("original","changed","clean","restored"):
        (folder / f"{mode}-{percent}.rgba").unlink(missing_ok=True)
run_hidden(repo / ".local/text-cargo/debug/text-live-hints.exe",folder)
for percent in (100,125,150):
    scale = percent/100
    images = {}
    for mode in ("original", "changed", "clean", "restored"):
        target = folder / f"{mode}-{percent}.rgba"
        images[mode] = Image.frombytes("RGBA",(3*percent,240*percent//100),target.read_bytes()).convert("RGB")
    for a,b in (("original","restored"),("changed","clean")):
        bounds = ImageChops.difference(images[a],images[b]).getbbox()
        assert bounds is None, (scale,a,b,bounds)
    diff = ImageChops.difference(images["original"],images["changed"])
    assert diff.crop(tuple(round(v*scale) for v in (220,8,252,40))).getbbox(), "Avatar did not repaint"
    for y,end in ((0,68),(68,176),(176,240)):
        assert diff.crop((0,round(y*scale),round(200*scale),round(end*scale))).getbbox(), (scale,y)
    print(scale, "Text and both Persona variants repaint and restore exactly")
