"""Build consumers affected since the last successful local development pass."""

import argparse
import hashlib
import json
import subprocess
import time
import tomllib
from pathlib import Path

import ruvis_pin as pin
from preparation import batch, lock

ROOT = pin.ROOT
KIT = "rufluent"
FILES = ("app.rs", "app.rvui", "dynamic.rs", "static.rs", "LICENSE-Chromium.txt")


def members():
    result = {}
    for folder in pin.WORKSPACE["members"]:
        base = ROOT / folder
        package = tomllib.loads((base / "Cargo.toml").read_text(encoding="utf8"))[
            "package"
        ]
        if "ruvue" in package.get("metadata", {}):
            result[package["name"]] = base
    return result


def outputs(base, library):
    paths = (
        [base / "ruvue-generated/views.rs"]
        if library
        else [base / "target/ruvue" / name for name in FILES]
    )
    return [pin.digest(p) if p.is_file() else None for p in paths]


def snapshot(cli, packages):
    files = {}
    for base in packages.values():
        for path in (base / "src").rglob("*"):
            if path.is_file():
                files[str(path.resolve())] = pin.digest(path)
    return dict(
        pin.preparation_inputs(cli),
        files=files,
        script=[
            pin.digest(Path(__file__).with_name(s))
            for s in ("dev.py", "preparation.py", "ruvis_pin.py")
        ],
        root=str(ROOT),
        packages=list(packages),
    )


def choose(old, now, packages):
    before, after = old.get("files", {}), now["files"]
    if (
        any(old.get(k) != v for k, v in now.items() if k != "files")
        or before.keys() != after.keys()
    ):
        return list(packages)
    changed = {p for p in after if before[p] != after[p]}
    if any(Path(p).suffix not in {".rv", ".css"} for p in changed):
        return list(packages)
    selected = []
    for name, base in packages.items():
        current = outputs(base, name == KIT)
        if (
            None in current
            or old["outputs"][name] != current
            or changed.intersection(old["dependencies"][name])
        ):
            selected.append(name)
    return selected


def checksum(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


def read(path):
    try:
        data = json.loads(path.read_bytes())
        if data.pop("checksum") == checksum(data):
            return data
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return {}


def develop(cli, names, *, all_targets=False):
    start = time.perf_counter()
    available = members()
    packages = {name: available[name] for name in [KIT, *names]}
    path = ROOT / "target/rust/dev-inputs.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    old = read(path)
    now = snapshot(cli, packages)
    selected = choose(old, now, packages)
    path.unlink(missing_ok=True)
    deps = old.get("dependencies", {})
    if selected:
        (path.parent / "ruvis-pin.json").unlink(missing_ok=True)
    result = batch(cli, selected)
    for name in selected:
        if name == KIT:
            deps[name] = [
                p for p in now["files"] if Path(p).is_relative_to(packages[KIT])
            ]
        else:
            sources = {
                str(Path(p.removeprefix("\\\\?\\")).resolve(strict=True))
                for p in result[name]["inputs"]
            }
            if not sources or not sources.issubset(now["files"]):
                raise RuntimeError(f"Untracked inputs for {name}, run tools/prepare.py")
            deps[name] = sorted(sources)
    if selected and snapshot(cli, packages) != now:
        raise RuntimeError("Inputs changed during prepare, retry")
    now.update(
        dependencies=deps,
        outputs={n: outputs(base, n == KIT) for n, base in packages.items()},
    )
    if any(None in hashes for hashes in now["outputs"].values()):
        raise RuntimeError("Incomplete generated outputs")
    targets = names if all_targets else [n for n in selected if n != KIT]
    prepared = time.perf_counter()
    if targets:
        subprocess.run(
            ["cargo", "ui-dev", *[a for n in targets for a in ("-p", n)]],
            cwd=ROOT,
            check=True,
        )
    elif selected:
        subprocess.run(["cargo", "build", "--locked", "-p", KIT], cwd=ROOT, check=True)
    now["checksum"] = checksum(now)
    path.write_text(json.dumps(now), encoding="utf8")
    print(
        json.dumps(
            {
                "reused": result.get(KIT, {}).get("reusedExports"),
                "prepared": selected,
                "consumers": targets,
                "prepare_ms": round((prepared - start) * 1000, 2),
                "build_ms": round((time.perf_counter() - prepared) * 1000, 2),
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "-p",
        dest="packages",
        required=True,
        action="append",
        choices=sorted(set(members()) - {KIT}),
    )
    parser.add_argument(
        "--all-targets", action="store_true", help="Always build every listed consumer"
    )
    args = parser.parse_args()
    lock()
    pin.check_renderer("git")
    lines = subprocess.check_output(
        ["cargo", "ui-dev", "--message-format=json"], cwd=pin.VUE
    ).splitlines()
    (cli,) = [
        Path(m["executable"])
        for m in map(json.loads, lines)
        if m.get("executable") and m["target"]["name"] == "ruvue"
    ]
    develop(cli, list(dict.fromkeys(args.packages)), all_targets=args.all_targets)
