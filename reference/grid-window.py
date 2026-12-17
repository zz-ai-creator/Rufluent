"""Render and exercise virtual grids on a private Windows desktop."""
from pathlib import Path
import os, shutil, subprocess, sys
from hidden_viewer import run_hidden

repo=Path(__file__).resolve().parents[1]
os.chdir(repo)
os.environ["SLINT_SCALE_FACTOR"]="1"
if "--replay" not in sys.argv:
    subprocess.run(["node","reference/grid-window.cjs"],check=True,timeout=85)
d=repo/".local/grid-virtual"
for i in range(108):
    run_hidden(os.getenv("SLINT_VIEWER") or repo/".local/bin/slint-viewer.exe",
               "--edition","1.19","--style","fluent","--backend","winit-skia-software",
               "--load-data",d/f"{i}.json","--screenshot",d/f"native-{i}.png",
               repo/"gallery/only-grid-virtual.slint")
subprocess.run([sys.executable,"reference/grid-virtual.py"],check=True)
run_hidden(shutil.which("node"),"reference/grid-virtual.cjs","mixed",timeout=60)
print("18 mixed-height keyboard and pointer cases passed")
