"""Exercise the Windows startup adapter with a native Slint Gallery."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image
from hidden_viewer import run_hidden

root=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,'-I','tools/windows-lcd.py'],cwd=root,check=True)
subprocess.run(['cargo','build','--manifest-path','verify/text-lcd/Cargo.toml','--bin','locale-probe',
                '--locked','--target-dir','.local/text-cargo','-j','6'],cwd=root,check=True)
out=Path(tempfile.mkdtemp(prefix='locale-',dir=root/'.local'))
print(out,flush=True)
os.environ.update(SLINT_SCALE_FACTOR='1',RUFLUENT_BACKGROUND_TEST='1',SLINT_BACKEND='winit-skia-software')
run_hidden(root/'.local/text-cargo/debug/locale-probe.exe',out)
print((out/'report.txt').read_text('utf8'))
for i in range(3):
    img=Image.frombytes('RGBA',(480,242),(out/f'{i}.rgba').read_bytes())
    img.save(out/f'{i}.png')
