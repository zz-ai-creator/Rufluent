"""Sample native motion using the Slint animation clock on a private desktop."""
import os
import subprocess
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hidden_viewer import run_hidden

root=Path(__file__).resolve().parents[1]
os.chdir(root)
log=root/".local/avatar-transition/result.log"
if "--private" in sys.argv:
    os.environ.update(SLINT_BACKEND="winit-skia-software",SLINT_SCALE_FACTOR="1",RUFLUENT_BACKGROUND_TEST="1")
    with log.open("w",encoding="utf8") as stream:
        for args in ([],["animated"],["reduced"]):
            subprocess.run([".local/text-cargo/debug/avatar-transition.exe",*args],check=True,
                       stdout=stream,stderr=subprocess.STDOUT,timeout=25)
else:
    subprocess.run(["node","reference/avatar-transition.cjs"],check=True,timeout=40)
    subprocess.run([sys.executable,"-I","tools/windows-lcd.py"],check=True)
    subprocess.run(["cargo","build","--locked","--features","tab-transition,slint/unstable-winit-030","--bin","avatar-transition",
                    "--manifest-path","verify/text-lcd/Cargo.toml","--target-dir",".local/text-cargo"],check=True,timeout=210)
    try:
        run_hidden(sys.executable,"-I",__file__,"--private",timeout=80)
    finally:
        if log.exists():
            print(log.read_text(encoding="utf8"))
