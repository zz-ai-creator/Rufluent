"""Run a native verification script without activating the interactive desktop."""
import argparse
import os
from pathlib import Path
import shutil

from hidden_viewer import run_hidden


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("select", "select-group", "menu-split", "cascade"))
    suite = parser.parse_args().suite
    os.chdir(Path(__file__).resolve().parents[1])
    log = Path(".local") / f"{suite}-desktop.log"
    log.parent.mkdir(exist_ok=True)
    log.write_text("", encoding="utf-8")
    script = (
        "try { & ./verify/" + suite + ".ps1 -PrivateDesktop *> " + log.as_posix()
        + " } catch { $_ | Out-String >> " + log.as_posix() + "; exit 1 }"
    )
    try:
        run_hidden(shutil.which("pwsh"), "-NoProfile", "-Command", script, timeout=180)
    finally:
        print(log.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
