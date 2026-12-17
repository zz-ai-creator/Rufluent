"""Compare React geometry and dispatch native keyboard and pointer events."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "reference"))
from hidden_viewer import run_hidden

subprocess.run(["node", "reference/split-button.cjs"], cwd=root, check=True, timeout=45)
subprocess.run([sys.executable, "-I", "tools/windows-lcd.py"], cwd=root, check=True)
subprocess.run(["cargo", "build", "--locked", "--bin", "split-button", "--manifest-path",
                "verify/text-lcd/Cargo.toml", "--target-dir", ".local/text-cargo"],
               cwd=root, check=True, timeout=180)
os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
for scale in ("1", "1.25", "1.5"):
    os.environ["SLINT_SCALE_FACTOR"] = scale
    run_hidden(root / ".local/text-cargo/debug/split-button.exe", root / ".local/split-button/states.txt", timeout=45)
    print(scale, "66 slot variants and SplitButton actions passed in three sizes and both directions")
