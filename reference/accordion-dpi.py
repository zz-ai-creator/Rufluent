"""Run one accordion comparison on a private Windows desktop."""
import argparse
import os
from pathlib import Path
import shutil
from hidden_viewer import run_hidden

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dpi", type=int, choices=(100, 125, 150, 175, 200))
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parents[1])
    log = Path(".local") / f"accordion-inline-{args.dpi}.log"
    log.parent.mkdir(exist_ok=True)
    log.write_text("", encoding="utf-8")
    command = f"& ./verify/accordion-inline.ps1 -Dpi {args.dpi}"
    if args.replay:
        command += " -Replay"
    script = ("try { " + command + f" *> {log.as_posix()}" +
              " } catch { $_ | Out-String >> " + log.as_posix() + "; exit 1 }")
    try:
        run_hidden(shutil.which("pwsh"), "-NoProfile", "-Command", script, timeout=180)
    finally:
        print(log.read_text(encoding="utf-8"))

if __name__ == "__main__":
    main()
