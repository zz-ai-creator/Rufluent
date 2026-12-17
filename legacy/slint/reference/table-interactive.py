"""Run the real keyboard/PrintWindow comparison on a never-activated desktop."""
from pathlib import Path
import shutil
import subprocess
import argparse
from hidden_viewer import run_hidden

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--suite", choices=["table","table-actions","table-select","table-combined","table-resize"], default="table")
parser.add_argument("--provider", action="store_true")
parser.add_argument("--replay", action="store_true")
args = parser.parse_args()
if args.provider and args.suite != "table":
    parser.error("--provider requires the table suite")
flag = "--provider" if args.provider else "--standard"
name = "table-provider" if args.provider else args.suite
log = root / ".local" / f"{name}-interactive.log"
if not args.replay:
    subprocess.run(["node",f"reference/{args.suite}.cjs",flag],cwd=root,check=True,timeout=90)
command = f"& ./verify/{args.suite}.ps1 -Replay" + (" -Provider" if args.provider else "")
try:
    run_hidden(shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-Command",
               "Set-Location -LiteralPath '" + str(root).replace("'", "''") + "'; " +
               "try { " + command + " *> .local/" + log.name + " } catch { $_ | Out-String | Add-Content .local/" + log.name + "; exit 1 }",
               timeout=180)
finally:
    if log.exists():
        print(log.read_text(encoding="utf-8")[-1600:])
