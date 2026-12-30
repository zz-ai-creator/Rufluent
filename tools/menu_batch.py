"""Replay pinned menu groups offline in one process, using menus.py's exact checks."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from PIL import Image

ROOT = Path.cwd().resolve()
TOOLS = ROOT / "tools"
OUTPUT = Path(__file__).resolve().parents[1] / "target/rust"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import menu_matrix
import ruvis_pin


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load_manifest(path, expected, cli):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    check(expected is None or expected.lower() == digest, "Unexpected index SHA-256")
    index = json.loads(raw)
    check(index["version"] == 1 and index["groups"] and
          len(index["groups"]) == index["totals"]["groups"], "Incomplete menu index")
    check(hashlib.sha256(cli).hexdigest() == index["recordedCliSha256"], "CLI hash mismatch")
    check(index.get("recordedRendererRevision") == ruvis_pin.REV, "Menu index Ruvis revision mismatch")
    check(Path(menu_matrix.__file__).resolve() == TOOLS / "menu_matrix.py", "Wrong menu_matrix import")
    for key in {"tools/menus.py", "tools/menu_matrix.py", *index["methodsAtSeal"]}:
        check((ROOT / key).resolve().is_relative_to(TOOLS), f"Unexpected method: {key}")
        check(hashlib.sha256((ROOT / key).read_bytes()).hexdigest() == index["sha256"][key],
              f"Scoring or capture method changed: {key}")
    return index, digest


def read_group(group, pins):
    """Keep just one group's compressed PNGs and input files resident."""
    native, reference = (ROOT / group[k] for k in ("native", "reference"))
    check(native != reference, "Same native and browser folder")
    files = {}
    for folder in (native, reference):
        check(folder.is_relative_to(ROOT) and folder.resolve(strict=True) == folder, f"Bad path: {folder}")
        prefix = folder.relative_to(ROOT).as_posix() + "/"
        for key, expected in pins.items():
            if key.startswith(prefix):
                path = ROOT / key
                check(path.resolve(strict=True) == path and path.is_relative_to(folder), f"Bad path: {path}")
                data = path.read_bytes()
                check(hashlib.sha256(data).hexdigest() == expected, f"SHA-256 mismatch: {key}")
                files[path] = data
    old = json.loads(files[native / "report.json"])
    hosts = []
    for path in sorted((p for p in files if p.parent == native and p.match("matrix*.trace.json")),
                       key=lambda p: p.name != "matrix.trace.json"):
        cases = json.loads(files[path])["cases"]
        group_hosts = {Path(case["result"]["executable"]).parent.name for case in cases}
        check(len(group_hosts) == 1, f"Unexpected hosts for {path.name}")
        hosts.append(group_hosts.pop())
        for case in cases:
            check(case["result"] == json.loads(files[native / (case["id"] + ".trace.json")]),
                  f"Profile trace mismatch: {case['id']}")
    check(hosts == group["matrices"], "Matrix hosts changed")
    frames = reference / "frames"
    attempts = [json.loads(line) for line in files[frames / "attempts.jsonl"].splitlines()]
    shots = {p.name for p in files if p.parent == native and p.suffix == ".png"}
    check(len(attempts) == len(shots) == group["images"] and
          {row["sample"] for row in attempts} == shots, "Browser sample inventory changed")
    for row in attempts:
        shot = reference / row["sample"]
        digest = pins[shot.relative_to(ROOT).as_posix()]
        check(row["hashes"] == [digest] * 5 and row["scale"] == int(shot.name.split("-")[1]) and
              files[frames / (digest + ".png")] == files[shot], f"Unstable capture: {shot.name}")
    return native, reference, old, files


def replay(name, native, reference, files, out, cli, renderer, binary):
    """The original scorer is a script. Scope its argv and I/O to this replay."""
    argv = [str(TOOLS / "menus.py"), str(cli), str(renderer), str(reference)]
    if name != "app":
        argv.append("--" + name)
    argv.extend(("--recheck", str(native)))
    read, image = Path.read_bytes, Image.open

    def original(path):
        path = path.absolute()
        if path == cli:
            return binary
        if path.parent == ROOT / "examples/menus":
            # fixture_file also compares this checkout input to the pinned original.
            return read(path)
        if path not in files:
            raise ValueError(f"Unpinned input: {path}")
        return files[path]

    def folder(source, prefix):
        check(source == native and source != out, f"Expected offline replay for {prefix}")
        return native, out

    def offline(*args, **kwargs):
        raise RuntimeError("No host or tool execution in offline mode")

    def open_png(path):
        return image(io.BytesIO(original(path)))

    # menus.py computes one RGB difference per pair, then crops all local regions.
    with (patch.object(sys, "argv", argv), patch.object(menu_matrix, "capture_folder", folder),
          patch.object(subprocess, "run", offline), patch.object(Path, "read_bytes", original),
          patch.object(Image, "open", open_png), (out / "score.log").open("x") as log,
          redirect_stdout(log)):
        try:
            runpy.run_path(argv[0])
        except SystemExit as exc:
            check(exc.code in (0, 1), f"Unexpected menus.py status: {exc.code}")
            return exc.code
        raise ValueError("Missing menus.py exit status")


def compare(old, current, status, group):
    def canonical(value):
        return json.dumps(value, sort_keys=True, allow_nan=False)

    differing = sorted(k for k in old.keys() | current.keys()
                       if k not in old or k not in current or canonical(old[k]) != canonical(current[k]))
    check(not differing, f"Original report mismatch: {', '.join(differing)}")
    check(status == int(bool(current["issues"])), "Unexpected scoring status")
    cases = current["cases"]
    aux = [v for k, v in current.items() if k.endswith("Steps")]
    actual = dict(mainSteps=sum(c["steps"] for c in cases.values()),
                  auxiliarySteps=sum(sum(row.values()) for row in aux),
                  boxes=sum(c["boxes"] for c in cases.values()),
                  maxEdge=max(c["maxEdge"] for c in cases.values()),
                  images=sum(len(c["regions"]) for c in cases.values()),
                  issues=len(current["issues"]))
    for key, value in actual.items():
        check(group[key] == value, f"Index mismatch: {key}")
    count = 1 + len(aux)
    check(len(group["matrices"]) == count, "Matrix count mismatch")
    return dict(**actual, native=group["native"], reference=group["reference"],
                matrices=count, profiles=count * len(cases),
                steps=actual["mainSteps"] + actual["auxiliarySteps"],
                status="existing-issues" if status else "passed", originalMatches=True,
                failures=current["issues"])


def audit(index, include, out, cli, renderer, binary):
    selected = include or list(index["groups"])
    check(len(set(selected)) == len(selected), "Repeated menu group")
    results, errors = {}, {}
    for name in selected:
        try:
            check(re.fullmatch("[a-z][a-z0-9-]*", name) and name in index["groups"],
                  f"Unknown menu group: {name}")
            group = index["groups"][name]
            target = out / name
            target.mkdir()
            native, web, old, files = read_group(group, index["sha256"])
            try:
                status = replay(name, native, web, files, target, cli, renderer, binary)
            finally:
                files.clear()
            current = json.loads((target / "report.json").read_bytes())
            results[name] = compare(old, current, status, group)
        except Exception as exc:
            errors[name] = f"{type(exc).__name__}: {exc}"
    totals = {key: sum(row[key] for row in results.values()) for key in
              ("matrices", "profiles", "mainSteps", "auxiliarySteps", "steps", "boxes", "images", "issues")}
    failed = sum(row["status"] == "existing-issues" for row in results.values())
    totals.update(selected=len(selected), passed=len(results) - failed, failed=failed, invalid=len(errors))
    return dict(groups=results, invalid=errors, totals=totals, exit=2 if errors else int(bool(failed)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--recheck", required=True, type=Path, metavar="INDEX")
    parser.add_argument("--sha256", help="Expected SHA-256 of the menu index")
    parser.add_argument("--include", nargs="+", metavar="GROUP")
    args = parser.parse_args()
    start = time.perf_counter()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT, prefix="menu-batch-"))
    print(out, flush=True)
    try:
        check(__debug__, "Assertions required")
        cli = args.cli.resolve(strict=True)
        binary = cli.read_bytes()
        index, digest = load_manifest(args.recheck, args.sha256, binary)
        renderer = args.renderer if str(args.renderer) == "git" else args.renderer.resolve()
        report = audit(index, args.include, out, cli, renderer, binary)
        report.update(index=str(args.recheck.resolve()), indexSha256=digest,
                      recordedCliSha256=index["recordedCliSha256"],
                      recordedRendererRevision=index["recordedRendererRevision"])
    except Exception as exc:
        report = dict(invalid={"index": f"{type(exc).__name__}: {exc}"}, exit=2)
    report["seconds"] = round(time.perf_counter() - start, 3)
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print({k: v for k, v in report.items() if k != "groups"})
    return report["exit"]


if __name__ == "__main__":
    sys.exit(main())
