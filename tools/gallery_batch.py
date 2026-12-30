"""Recheck existing Gallery captures, or verify a saved batch without comparing pixels.

Run from the repository root. Exit 0 for a pass, 1 for measured differences,
2 for incomplete evidence, changed inputs or outputs, or invocation errors.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

import PIL

ROOT = Path("target/rust").resolve()
TOOLS = Path(__file__).resolve().parent
SCRIPTS = ("gallery_batch.py", "gallery_review.py", "gallery_controls.py", "gallery_rail.py")
OUTPUTS = {"review": ("report.json", "index.html"), "rail": ("report.json", "gaps.json", "index.html")}
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs(folders):
    records = {}
    for name, folder in folders.items():
        files = list(folder.glob("*.png"))
        if name == "native":
            files.extend(folder.glob("*.regions.json"))
            files.extend(folder.glob("report.json"))
        else:
            files.extend(folder.glob("*.json"))
        records[name] = {"path": str(folder), "files": {p.name: sha(p) for p in sorted(files)}}
    return {"python": sys.version, "pillow": PIL.__version__,
            "tools": {s: sha(TOOLS / s) for s in SCRIPTS}, "captures": records}


def artifacts(name, path):
    if path.parent != ROOT or not path.name.startswith(f"gallery-{name}-"):
        raise ValueError(f"Invalid {name} output path: {path}")
    return {f: sha(path / f) for f in OUTPUTS[name]}


def summary(rows, field="issues"):
    if not rows:
        raise ValueError("Empty comparison")
    failed = [k for k, v in rows.items() if v[field]]
    return {"passed": len(rows) - len(failed), "total": len(rows), "failed": failed}


def run(name, args):
    start = perf_counter()
    result = {"status": 2}
    try:
        proc = subprocess.run([sys.executable, "-B", TOOLS / f"gallery_{name}.py", *args],
                              capture_output=True, encoding="utf8", env=dict(os.environ, PYTHONIOENCODING="utf8"))
        result.update(exitCode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
        if not proc.stdout.strip():
            raise ValueError("Missing output directory")
        path = Path(proc.stdout.splitlines()[0]).resolve()
        result["path"] = str(path)
        result["outputs"] = artifacts(name, path)
        rows = json.loads((path / "report.json").read_bytes())
        if name == "review":
            counts = {"controls": summary(rows["regions"])}
        else:
            counts = {"rail": summary(rows), "gaps": summary(json.loads((path / "gaps.json").read_bytes()), "failed")}
        result["counts"] = counts
        if "Traceback (most recent call last)" in proc.stderr:
            raise ValueError(f"{name} terminated with an exception")
        if proc.returncode != int(any(c["failed"] for c in counts.values())):
            raise ValueError(f"{name} exit code conflicts with report")
        result["status"] = proc.returncode
    except ERRORS as exc:
        result["error"] = str(exc)
    result["seconds"] = round(perf_counter() - start, 4)
    return result


def verify(out, folders):
    report = out / "report.json"
    if sha(report) != (out / "report.sha256").read_text("ascii").strip():
        raise ValueError("Changed batch report")
    saved = json.loads(report.read_bytes())
    if saved["inputs"] != inputs(folders):
        raise ValueError("Tool versions or capture files changed")
    for name in OUTPUTS:
        group = saved["groups"][name]
        if group["status"] not in (0, 1):
            raise ValueError(f"Incomplete {name} group")
        if group["outputs"] != artifacts(name, Path(group["path"]).resolve()):
            raise ValueError(f"Changed {name} outputs")
    if saved["status"] != max(g["status"] for g in saved["groups"].values()) or "error" in saved:
        raise ValueError("Inconsistent or incomplete batch")
    return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("native", "controls", "groups", "panels", "rail")
    for name in names:
        parser.add_argument(name, type=Path, metavar=name.upper())
    parser.add_argument("--verify-only", type=Path, metavar="DIR", help="Check hashes only. No new measurements.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions")
    folders = {name: getattr(args, name).resolve() for name in names}
    start = perf_counter()
    if args.verify_only:
        batch = verify(args.verify_only, folders)
        print("Verified saved results by hash only")
    else:
        ROOT.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(dir=ROOT, prefix="gallery-batch-"))
        print(out, flush=True)
        native, controls, groups, panels, rail = folders.values()
        batch = {"inputs": inputs(folders)}
        batch["groups"] = {"review": run("review", [native, controls, groups, panels]),
                           "rail": run("rail", [native, rail])}
        batch["status"] = max(group["status"] for group in batch["groups"].values())
        if batch["inputs"] != inputs(folders):
            batch.update(status=2, error="Inputs changed during comparison")
        batch["seconds"] = round(perf_counter() - start, 4)
        report = out / "report.json"
        report.write_text(json.dumps(batch, indent=2), encoding="utf8")
        (out / "report.sha256").write_text(sha(report) + "\n", encoding="ascii")
    for name, group in batch["groups"].items():
        if "error" in group:
            print(name, group["error"], file=sys.stderr)
        for key, counts in group.get("counts", {}).items():
            print(key, counts["passed"], "/", counts["total"])
    if "error" in batch:
        raise ValueError(batch["error"])
    return batch["status"]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ERRORS as error:
        print(error, file=sys.stderr)
        sys.exit(2)
