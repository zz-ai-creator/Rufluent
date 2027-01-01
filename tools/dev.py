"""Build consumers affected since the last successful local development pass."""

import argparse
import hashlib
import json
import os
import re
import stat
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
        src = base / "src"
        for path in (src, *src.rglob("*")):
            meta = path.lstat()
            if (
                stat.S_ISLNK(meta.st_mode)
                or getattr(meta, "st_file_attributes", 0)
                & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError(
                    f"Redirected development source {path}, use full preparation"
                )
            if stat.S_ISREG(meta.st_mode):
                files[str(path)] = pin.digest(path)
    for part in ("build.rs", "src/lib.rs"):
        path = ROOT / "tools/dev-host" / part
        files[str(path)] = pin.digest(path)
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


def local_path(path):
    return str(Path(path.removeprefix("\\\\?\\")).resolve(strict=True))


def relinkable(old, now, packages):
    if not old.get("index") or any(
        old.get(k) != v for k, v in now.items() if k != "files"
    ):
        return None
    if old["files"].keys() != now["files"].keys():
        return None
    changes = [p for p, h in now["files"].items() if old["files"][p] != h]
    if len(changes) != 1 or any(
        outputs(base, n == KIT) != old["outputs"][n] for n, base in packages.items()
    ):
        return None
    for source, contract, factory in old["index"]["getters"]:
        if local_path(source) == changes[0]:
            return source, contract, factory
    return None


def rebind(previous, index, apps):
    source, contract, old = previous
    candidates = [
        f for path, key, f in index["getters"] if (path, key) == (source, contract)
    ]
    if (
        len(candidates) != 1
        or candidates[0] == old
        or candidates[0] not in index["ranges"]
    ):
        return False
    updates = {}
    for base in apps:
        for name in ("dynamic.rs", "static.rs"):
            file = base / "target/ruvue" / name
            data = file.read_bytes()
            symbol = b"::rufluent::views::" + old.encode()
            if data.count(old.encode()) != 1 or not any(
                line.startswith(b"const FACTORIES:") and symbol in line
                for line in data.splitlines()
            ):
                return False
            updates[file] = data.replace(
                symbol, b"::rufluent::views::" + candidates[0].encode()
            )
    for file, data in updates.items():
        file.write_bytes(data)
    return True


def project_views(packages, index):
    base = packages[KIT]
    data = (base / "ruvue-generated/views.rs").read_bytes()
    if hashlib.sha256(data).hexdigest() != index["sha256"]:
        raise RuntimeError("Generated library changed during preparation")
    required = set()
    for n, app in packages.items():
        if n != KIT:
            for name in ("dynamic.rs", "static.rs"):
                code = (app / "target/ruvue" / name).read_bytes()
                required.update(
                    m.decode()
                    for m in re.findall(
                        rb"rufluent::views::(__factory_[0-9a-f]{64})", code
                    )
                )
    ranges = index["ranges"]
    if not required or not required.issubset(ranges):
        return 0
    start = min(pair[0] for pair in ranges.values())
    end = max(pair[1] for pair in ranges.values())
    pieces = [data[:start]]
    for key in sorted(required):
        a, b = ranges[key]
        pieces.append(data[a:b])
    pieces.append(data[end:])
    projected = b"".join(pieces)
    file = base / "target/ruvue/selected.rs"
    if not file.exists() or file.read_bytes() != projected:
        file.write_bytes(projected)
    return len(required)


def split_host(base, module):
    """Keep application bindings in the binary. Only the stable desktop host is shared."""
    text = (base / "target/ruvue/dynamic.rs").read_text(encoding="utf8")
    body = "\nmod rv_component {"
    catalog = "\nconst CATALOG:"
    start = "\nconst FACTORIES:&[ruvue_runtime::native_view::Factory]=&["
    end = "];\nconst DEMAND_SAFE:"
    trailer = "\npub(super) fn run() { main() }\n}\npub fn run() {ruvue_ui::run()}\n"
    path = 'concat!(env!("CARGO_MANIFEST_DIR"),"/target/ruvue/app.rvui")'
    call = "&document().plan,FACTORIES,native_full()"
    if not text.endswith(trailer) or any(
        text.count(m) != 1 for m in (body, catalog, start, end, path, call)
    ):
        return None
    prefix, rest = text.removesuffix(trailer).split(body)
    marker = "#[allow(dead_code,unused_imports,clippy::all)]\nmod ruvue_ui {\nuse ::ruvue::*;"
    if (
        prefix.count(marker) != 1
        or call not in prefix
        or path not in prefix
        or prefix.count("FACTORIES") != 1
    ):
        return None
    if not (0 <= rest.find(catalog) < rest.find(start) < rest.find(end)):
        return None
    implementation, rest = rest.split(catalog)
    fields, rest = rest.split(start)
    if not fields.startswith('&str="') or fields.count("\nconst FIELDS:") != 1:
        return None
    bindings, safe = rest.split(end)
    if not re.fullmatch(
        r"(?:rv_component(?:_\d+)?::binding::create|::rufluent::views::__factory_[0-9a-f]{64})(?:,(?:rv_component(?:_\d+)?::binding::create|::rufluent::views::__factory_[0-9a-f]{64}))*",
        bindings,
    ):
        return None
    table = f"&'static [::ruvue::ruvue_runtime::native_view::Factory;{bindings.count(',') + 1}]"
    host = prefix.replace(
        path,
        json.dumps((base / "target/ruvue/app.rvui").as_posix(), ensure_ascii=False),
    )
    host = host.replace(
        call, '&document().plan,*BOUND.get().expect("host not bound"),native_full()'
    )
    host += catalog + fields + "\nconst DEMAND_SAFE:" + safe
    # A stale launcher must fail to link to a different host of the same arity.
    entry = "bind_" + hashlib.sha256(host.encode()).hexdigest()
    host += f"""
static BOUND:std::sync::OnceLock<{table}>=std::sync::OnceLock::new();
pub(super) fn run(table:{table}) {{
    assert!(BOUND.set(table).is_ok());
    main()
}}
}}
pub fn {entry}(table:{table}) {{ruvue_ui::run(table)}}
"""
    launcher = prefix.split(marker)[0] + marker
    launcher += body + implementation + f"\nconst FACTORIES:{table}=&[{bindings}];\n"
    launcher += f"pub(super) fn run() {{ ::rufluent_dev_host::{module}::{entry}(FACTORIES) }}\n}}\npub fn run() {{ruvue_ui::run()}}\n"
    return f"pub mod {module} {{\n{host}}}\n", launcher


def write_changed(file, content):
    data = content.encode()
    if not file.exists() or file.read_bytes() != data:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)


def stable_hosts(packages, targets, env):
    env.pop("RUFLUENT_DEV_HOST", None)
    if "CI" in env or not targets:
        return []
    hosts = []
    features = []
    for name, base in packages.items():
        if name == KIT:
            continue
        manifest = tomllib.loads((base / "Cargo.toml").read_text(encoding="utf8"))
        if manifest.get("features", {}).get("dev-host") != ["dep:rufluent-dev-host"]:
            continue
        pair = split_host(base, name.replace("-", "_"))
        if not pair:
            continue
        host, launcher = pair
        hosts.append(host)
        write_changed(base / "target/ruvue/launch.rs", launcher)
        if name in targets:
            features.extend(["--features", name + "/dev-host"])
    if features:
        path = ROOT / "tools/dev-host/target/hosts.rs"
        write_changed(path, "".join(hosts))
        env["RUFLUENT_DEV_HOST"] = str(path)
    return features


def develop(cli, names, *, all_targets=False, timings=None, library=None):
    start = time.perf_counter()
    available = members()
    packages = {name: available[name] for name in [KIT, *names]}
    path = ROOT / "target/rust/dev-inputs.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    old = read(path)
    now = snapshot(cli, packages)
    selected = choose(old, now, packages)
    # Auxiliary sources can be cleaned independently of the CLI outputs.
    if any(
        not (ROOT / f).is_file() or pin.digest(ROOT / f) != digest
        for f, digest in old.get("host_inputs", {}).items()
    ):
        all_targets = True
    path.unlink(missing_ok=True)
    deps = old.get("dependencies", {})
    if selected:
        (path.parent / "ruvis-pin.json").unlink(missing_ok=True)
    previous = relinkable(old, now, packages) if KIT in selected else None
    result = batch(cli, [KIT], library) if previous else batch(cli, selected)
    index = result[KIT]["factoryIndex"] if KIT in selected else old["index"]
    reused = False
    if previous:
        consumers = [n for n in selected if n != KIT]
        reused = rebind(previous, index, [packages[n] for n in consumers])
        if not reused:
            result.update(batch(cli, consumers))
    for name in selected:
        if name == KIT:
            deps[name] = [
                p for p in now["files"] if Path(p).is_relative_to(packages[KIT])
            ]
        elif not reused:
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
        index=index,
        dependencies=deps,
        outputs={n: outputs(base, n == KIT) for n, base in packages.items()},
    )
    if any(None in hashes for hashes in now["outputs"].values()):
        raise RuntimeError("Incomplete generated outputs")
    targets = names if all_targets else [n for n in selected if n != KIT]
    factories = (
        project_views(packages, index) if targets and "CI" not in os.environ else 0
    )
    env = os.environ.copy()
    env.pop("RUFLUENT_SELECTED_VIEWS", None)
    if factories:
        env["RUFLUENT_SELECTED_VIEWS"] = str(packages[KIT] / "target/ruvue/selected.rs")
    features = stable_hosts(packages, targets, env)
    now["host_inputs"] = old.get("host_inputs", {})
    if targets:
        now["host_inputs"] = {}
        if features:
            aux = [ROOT / "tools/dev-host/target/hosts.rs"]
            aux.extend(
                base / "target/ruvue/launch.rs"
                for base in packages.values()
                if (base / "target/ruvue/launch.rs").exists()
            )
            now["host_inputs"] = {
                p.relative_to(ROOT).as_posix(): pin.digest(p) for p in aux
            }
    prepared = time.perf_counter()
    if targets:
        subprocess.run(
            ["cargo", "ui-dev", *features, *[a for n in targets for a in ("-p", n)]],
            cwd=ROOT,
            env=env,
            check=True,
        )
    elif selected:
        subprocess.run(
            ["cargo", "build", "--locked", "-p", KIT], cwd=ROOT, env=env, check=True
        )
    now["checksum"] = checksum(now)
    path.write_text(json.dumps(now), encoding="utf8")
    print(
        json.dumps(
            {
                **(timings or {}),
                "rebound": reused,
                "factories": factories,
                "stable_hosts": features[1::2],
                "reused": result.get(KIT, {}).get("reusedExports"),
                "prepared": list(result),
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
    started = time.perf_counter()
    library = pin.verify_development(KIT)
    verified = time.perf_counter()
    lines = subprocess.check_output(
        ["cargo", "ui-dev", "--message-format=json"], cwd=pin.VUE
    ).splitlines()
    (cli,) = [
        Path(m["executable"])
        for m in map(json.loads, lines)
        if m.get("executable") and m["target"]["name"] == "ruvue"
    ]
    develop(
        cli,
        list(dict.fromkeys(args.packages)),
        all_targets=args.all_targets,
        library=library,
        timings={
            "verify_ms": round((verified - started) * 1000, 2),
            "compiler_ms": round((time.perf_counter() - verified) * 1000, 2),
        },
    )
