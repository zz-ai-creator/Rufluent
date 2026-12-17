"""Run both Slint menu probes away from the interactive desktop."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]
log = root / ".local/menu-traversal.log"
log.parent.mkdir(exist_ok=True)
log.write_text("", encoding="utf8")
os.environ["RUFLUENT_MENU_LOG"] = str(log)
try:
    run_hidden(shutil.which("node"), root / "reference/menu-traversal.cjs", "--native", timeout=165)
finally:
    print(log.read_text(encoding="utf8"))
