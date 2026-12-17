"""Run serial UIA exercises against four verified desktop builds."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from desktop_uia import root, workload_sources
from evidence import digest


def verify(directory, library, engine, renderer, revision=None):
    suffix = f"fluent-{engine}-{renderer}.json"
    build = json.loads((directory / ("build-"+suffix)).read_bytes())
    audit = json.loads((directory / ("audit-"+suffix)).read_bytes())
    if audit["engine"] != engine or audit["renderer"] != renderer or build["engine"] != engine:
        raise ValueError("Unexpected engine or renderer: "+suffix)
    if "binary" in build and "executable" not in build:
        if (build["workload"]!="fluent" or build["renderer"]!=renderer
                or build["entry"]!=digest(library/"examples/performance/App.ruvue")
                or build["binary"]!=audit["files"]["App.exe"]["sha256"]
                or build["files"]!={k:v["sha256"] for k,v in audit["files"].items() if k!="App.exe"}):
            raise ValueError("Inconsistent build hashes: "+suffix)
        matches = [p.resolve() for p in (directory/"hosts").glob("*/App.exe") if digest(p)==build["binary"]]
        if len(matches)!=1:
            raise ValueError("Expected one matching application: "+suffix)
        app = matches[0]
    else:
        if not build["ok"] or build["requestedRenderer"]!=renderer:
            raise ValueError("Unsuccessful build: "+suffix)
        if not Path(build["entry"]).as_posix().endswith("examples/performance/App.ruvue"):
            raise ValueError("Unexpected desktop entry")
        app = Path(build["executable"]).resolve(strict=True)
    for relative, expected in workload_sources().items():
        if revision:
            blob = subprocess.check_output(["git","show",revision+":"+relative])
            expected = hashlib.sha256(blob).hexdigest()
        if digest(library / relative) != expected:
            raise ValueError("Different workload source: "+relative)
    if app.name!="App.exe" or not app.is_relative_to(directory.resolve()):
        raise ValueError("Unexpected desktop binary location")
    for name, file in audit["files"].items():
        if name.lower().endswith((".exe",".dll")):
            if Path(name).name != name or digest(app.parent/name)!=file["sha256"]:
                raise ValueError("Desktop binary mismatch: "+name)
    if audit["files"]["App.exe"]["sha256"] != digest(app):
        raise ValueError("Executable mismatch")
    return app


def host_evidence(directory, name, binary):
    path = directory/("result-fluent-"+name+".json")
    data = json.loads(path.read_bytes())
    engine, renderer = name.split("-")
    if data["sha256"] != digest(binary) or data["workload"]!="fluent" or len(data["runs"])!=5:
        raise ValueError("Mismatched host run: "+name)
    for record in [data["first"], *data["runs"]]:
        ready = record["ready"]
        if (ready["engine"]!=engine or ready["renderer"]!=renderer or ready["debug"]
                or (ready["width"],ready["height"],ready["scale"])!=(800,600,1)):
            raise ValueError("Different window configuration: "+name)
        gpu = ready["gpu"]
        if renderer=="gles" and (not gpu or "ANGLE" not in gpu or "Direct3D11" not in gpu
                                 or "Microsoft Basic Render" in gpu or "WARP" in gpu):
            raise ValueError("Expected hardware ANGLE D3D11: "+name)
        if renderer=="software" and gpu is not None:
            raise ValueError("Unexpected GPU: "+name)
        done = record["done"]
        if done["ok"] is not True or done["rows"]!=100 or done["edits"]!=101:
            raise ValueError("Incomplete desktop workload: "+name)
    return dict(reportSha256=digest(path),processes=6,
                renderer=renderer,engine=engine,budgets=data["summary"]["budgets"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--library",type=Path)
    parser.add_argument("--revision",help="Frozen source commit instead of worktree")
    parser.add_argument("--listen-first",action="store_true",help="Start UIA subscriptions before each application")
    parser.add_argument("--pair-host",action="store_true",help="Require four matching desktop timing reports")
    parser.add_argument("--verify-only",action="store_true")
    parser.add_argument("--out",type=Path,default=root/"matrix")
    args = parser.parse_args()
    directory = args.directory
    library = args.library or directory/"lib"
    revision = subprocess.check_output(["git","rev-parse","--verify","--end-of-options",
                                       args.revision+"^{commit}"],text=True).strip() if args.revision else None
    jobs = {engine+"-"+renderer:verify(directory,library,engine,renderer,revision)
            for engine in ("quickjs","v8") for renderer in ("software","gles")}
    timing = {name:host_evidence(directory,name,app) for name,app in jobs.items()} if args.pair_host else {}
    if args.verify_only:
        print("Verified",*jobs)
        return 0
    args.out.mkdir(parents=True,exist_ok=False)
    manifest = dict(listener="beforeLaunch" if args.listen_first else "afterLaunch",host=timing,revision=revision,sources=workload_sources(library),
                    binaries={name:digest(binary) for name,binary in jobs.items()})
    (args.out/"manifest.json").write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    failed = []
    for name,binary in jobs.items():
        path = args.out / (name+".json")
        result = subprocess.run([sys.executable,"tools/desktop_uia.py","--binary",str(binary),
                                 "--library",str(library),"--exercise","--out",str(path),
                                 *(["--listen-first"] if args.listen_first else [])],timeout=95,capture_output=True)
        path.with_suffix(".log").write_bytes(result.stdout + result.stderr)
        print(name,result.returncode,flush=True)
        if result.returncode or not path.is_file():
            failed.append(name)
    print("Failed:",failed)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
