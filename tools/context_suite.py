"""Capture or replay pinned context examples, retaining every strict result."""
from dataclasses import dataclass
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from ruvis_pin import renderer_path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "tools/reference"
OUTPUT = ROOT / "target/rust"
CASES = {
    name: (name.replace("-", "_"), [])
    for name in (
        "context-providers", "option-contexts", "accordion-contexts",
        "label-contexts", "surface-contexts", "rating-context", "nav-providers",
        "portal", "identity-context", "menu-context", "grid-context",
        "box-context", "tree-context", "page-context", "presence_group",
    )
}
CASES.update({
    "form-providers": ("form_scopes", []),
    "announce": ("announcements", []),
    "position-context": ("popovers", ["--position-context"]),
    "surface-popover": ("inline_popover", []),
})


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def baseline(folder):
    files = sorted(p for p in folder.iterdir() if p.suffix in {".json", ".png"})
    if not files:
        raise ValueError(f"No reference data in {folder}")
    return {p.name: digest(p) for p in files}


def run(command, cwd, log):
    with log.open("wb") as output:
        status = subprocess.run(command, cwd=cwd, stdout=output, stderr=subprocess.STDOUT)
    return status.returncode


@dataclass(frozen=True)
class Scenario:
    capture: str
    checker: str
    browser_flags: tuple = ()
    native_flags: tuple = ()


def run_suite(suite, description, cases, *, allow_git=False):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("--case", action="append", choices=cases, dest="cases")
    parser.add_argument("--replay", type=Path, help="Earlier suite report.json")
    args = parser.parse_args()
    cli = args.cli.resolve(strict=True)
    renderer = args.renderer if allow_git and str(args.renderer) == "git" else renderer_path(args.renderer)
    previous = json.loads(args.replay.read_bytes())["cases"] if args.replay else None
    OUTPUT.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT, prefix=f"{suite}-suite-"))
    print(out, flush=True)
    report = {"cli": digest(cli), "renderer": str(renderer), "cases": {}}
    selected = args.cases or (list(previous) if previous is not None else list(cases))
    if not selected or set(selected) - cases.keys():
        parser.error(f"Expected at least one known {suite} scenario")
    for name in dict.fromkeys(selected):
        scenario = cases[name]
        result = report["cases"][name] = {}
        try:
            if previous is None:
                log = out / f"{name}.capture.log"
                result["capture"] = run(["node", f"{scenario.capture}.cjs", *scenario.browser_flags], REFERENCE, log)
                if result["capture"]:
                    raise ValueError(f"Reference failed. See {log.name}")
                folder = REFERENCE / log.read_text(encoding="utf-8").splitlines()[0].strip()
            else:
                folder = OUTPUT / previous[name]["reference"]
            folder = folder.resolve(strict=True)
            if folder.parent != OUTPUT.resolve():
                raise ValueError("Reference must be directly under target/rust")
            result.update(reference=folder.name, hashes=baseline(folder))
            if previous is not None and result["hashes"] != previous[name]["hashes"]:
                raise ValueError("Reference files changed since capture")
            log = out / f"{name}.native.log"
            result["exit"] = run([sys.executable, "-B", f"tools/{scenario.checker}.py",
                                  cli, renderer, folder, *scenario.native_flags], ROOT, log)
            result["log"] = log.name
        except (OSError, ValueError, KeyError, IndexError) as error:
            result["error"] = str(error)
        (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(name, result.get("error", result.get("exit")), flush=True)
    return int(any(r.get("exit") != 0 for r in report["cases"].values()))


def main():
    cases = {name: Scenario(name, checker, native_flags=tuple(flags)) for name, (checker, flags) in CASES.items()}
    return run_suite("context", __doc__, cases)


if __name__ == "__main__":
    sys.exit(main())
