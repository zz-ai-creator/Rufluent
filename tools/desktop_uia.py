"""Build and run a process-scoped Windows UIA probe against the performance desktop app."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import queue
import threading

from evidence import digest

root = Path(".local/m10/desktop")
source = Path("tools/desktop/WindowProbe.cs")
entry = Path("examples/performance/App.ruvue")


def workload_sources(library=Path(".")):
    components = Path("crates/rufluent/components")
    return {p.as_posix():digest(library / p) for p in [entry, *(components/("R"+name+".ruvue")
            for name in ("Theme","Input","FieldSurface","Button"))]}


def build():
    framework = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
    root.mkdir(parents=True, exist_ok=True)
    exe = root / ("uia-" + digest(source)[:12] + ".exe")
    references = ["UIAutomationClient", "UIAutomationTypes", "WindowsBase"]
    subprocess.run([str(framework/"csc.exe"), "/nologo", "/target:exe", "/out:"+str(exe),
                    "/r:System.Web.Extensions.dll",
                    *["/r:"+str(framework/"WPF"/(name+".dll")) for name in references],
                    str(source)], check=True, timeout=30)
    return exe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--pid",type=int)
    target.add_argument("--binary",type=Path)
    parser.add_argument("--library",type=Path)
    parser.add_argument("--exercise",action="store_true")
    parser.add_argument("--listen-first",action="store_true",help="Subscribe before creating the window")
    parser.add_argument("--immediate",action="store_true",help="Diagnostic only: enqueue key up immediately")
    parser.add_argument("--build-only",action="store_true")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    if not args.build_only and not args.binary and (not args.pid or args.pid<1):
        parser.error("Provide the executable or a desktop application PID")
    exe = build()
    if args.build_only:
        print("Compiled",exe)
        return 0
    if args.immediate and not args.exercise:
        parser.error("--immediate requires --exercise")
    mode = "immediate" if args.immediate else "exercise" if args.exercise else "inspect"
    output = args.out or root / (mode+".json")
    if output.resolve() in {exe.resolve(),entry.resolve(),source.resolve()} or output.suffix.lower()!=".json":
        parser.error("Use a separate JSON report path")
    if output.exists():
        parser.error("Choose a new report path to retain the previous run")
    binary = args.binary.resolve(strict=True) if args.binary else None
    fingerprint = digest(binary) if binary else None
    if args.listen_first and (not binary or not args.exercise):
        parser.error("--listen-first requires --binary and --exercise")
    app = watcher = None
    try:
        if args.listen_first:
            watcher = subprocess.Popen([str(exe),"listen",mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            ready = queue.Queue()
            threading.Thread(target=lambda:ready.put(watcher.stdout.readline()),daemon=True).start()
            if ready.get(timeout=10).strip()!=b"ready":
                raise ValueError("Listener registration failed")
        if binary:
            app = subprocess.Popen([str(binary)],cwd=binary.parent)
        pid = app.pid if app else args.pid
        if watcher:
            raw = watcher.communicate((str(pid)+"\n").encode(),timeout=55)[0]
            status = watcher.returncode
        else:
            proc = subprocess.run([str(exe),str(pid),mode],capture_output=True,timeout=55)
            raw,status = proc.stdout,proc.returncode
        report = json.loads(raw)
    except (subprocess.TimeoutExpired,ValueError,queue.Empty,OSError) as error:
        report = dict(results={},errors=[type(error).__name__])
        status = 1
    finally:
        if watcher and watcher.poll() is None:
            watcher.kill()
            watcher.wait(timeout=5)
        if app and app.poll() is None:
            app.terminate()
            app.wait(timeout=5)
    report.update(mode=mode,listener="beforeLaunch" if args.listen_first else "afterLaunch",probe=digest(source),entry=digest(entry),binary=fingerprint,
                  sources=workload_sources(args.library) if args.library else None,launcher=digest(Path(__file__)))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["results"],report["errors"])
    return status


if __name__ == "__main__":
    sys.exit(main())
