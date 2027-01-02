"""Verify the Ruvue checkout and its bundled Ruvis in workspaces and generated hosts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))["workspace"]
PIN = WORKSPACE["metadata"]["rufluent"]
VUE_REV, REV = PIN["ruvue-rev"], PIN["ruvis-rev"]
SNAPSHOT = PIN["ruvis-snapshot"]
for value, length in ((VUE_REV, 40), (REV, 40), (SNAPSHOT, 64)):
    if len(value) != length or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Expected full lowercase Git revisions and Ruvis inventory SHA-256")
VUE = (ROOT / WORKSPACE["dependencies"]["ruvue"]["path"]).resolve().parents[1]
SOURCE = f"ruvue:{VUE_REV}/vendor/ruvis:{REV}@sha256:{SNAPSHOT}"


def run(*args):
    return subprocess.check_output(args, text=True, encoding="utf-8").strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifests():
    """Identity of build inputs not covered by component dependency selection."""
    files = ["Cargo.toml", "Cargo.lock", ".cargo/config.toml"]
    files.extend(f"{member}/Cargo.toml" for member in WORKSPACE["members"])
    return {file: digest(ROOT / file) for file in files}


def preparation_inputs(cli):
    return dict(cli=digest(cli), inputs=manifests())


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def verify_files(git_root, rev, directory, inputs):
    """Check bytes against committed objects without reading a dirty sibling as a dependency."""
    tree = run("git", "-C", git_root, "ls-tree", "-rz", rev, "--", *inputs)
    tracked = set()
    for entry in tree.rstrip("\0").split("\0"):
        info, name = entry.split("\t", 1)
        tracked.add(name)
        path = directory / name
        if path.is_symlink() or path.resolve(strict=True) != path:
            raise ValueError(f"Unexpected redirected source {path}")
        raw = path.read_bytes()
        expected = info.split()[-1]
        if git_blob(raw) != expected and (b"\0" in raw or git_blob(raw.replace(b"\r\n", b"\n")) != expected):
            raise ValueError(f"Source differs from {rev} at {path}")
    return tracked


def verify_inventory(repo, manifest, expected):
    if digest(manifest) != expected:
        raise ValueError("Ruvis inventory SHA-256 mismatch")
    entries = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        if name in entries:
            raise ValueError(f"Duplicate Ruvis inventory entry {name}")
        entries[name] = checksum
    if (repo / "Cargo.toml").resolve(strict=True) != repo / "Cargo.toml":
        raise ValueError("Redirected Ruvis manifest")
    for key in (".cargo", "build.rs", "rust-toolchain", "rust-toolchain.toml"):
        if os.path.lexists(repo / key):
            raise ValueError(f"Unexpected Ruvis input {key}")
    actual = {"Cargo.toml"}
    for directory in ("crates", "vendor"):
        base = repo / directory
        for item in [base, *base.rglob("*")]:
            if item.is_symlink() or item.resolve(strict=True) != item:
                raise ValueError(f"Redirected Ruvis input {item}")
            if not item.is_dir():
                actual.add(item.relative_to(repo).as_posix())
    if actual != entries.keys():
        raise ValueError(f"Unexpected Ruvis file set: {sorted(actual ^ entries.keys())}")
    for name, checksum in entries.items():
        if digest(repo / name) != checksum:
            raise ValueError(f"Unexpected Ruvis contents at {name}")
    return actual


def check_checkout(repo):
    repo = repo.resolve(strict=True)
    if repo != VUE / "vendor/ruvis":
        raise ValueError(f"Expected the Ruvis snapshot from {VUE}, got {repo}")
    if run("git", "-C", VUE, "rev-parse", "HEAD") != VUE_REV:
        raise ValueError(f"Expected Ruvue {VUE_REV} at {VUE}")
    inventory = VUE / "crates/ruvue-build/src/ruvis-snapshot.sha256"
    files = verify_inventory(repo, inventory, SNAPSHOT)
    if run("git", "-C", VUE, "ls-files", "-oz", "--", "crates", "apps/cli"):
        raise ValueError("Untracked Ruvue inputs")
    tracked = verify_files(VUE, VUE_REV, VUE, ["Cargo.toml", "crates", "apps/cli", "vendor/ruvis"])
    if {f"vendor/ruvis/{name}" for name in files} - tracked:
        raise ValueError("Untracked Ruvis snapshot files")
    return dict(revision=REV, ruvue=VUE_REV, snapshot=SNAPSHOT, files=len(files), checkout=str(repo))


def check_upstream(repo):
    """Optional release check against the Git objects of the adjacent Ruvis clone."""
    vendored = VUE / "vendor/ruvis"
    names = verify_files(repo, REV, vendored, ["Cargo.toml", "crates", "vendor"])
    if names != verify_inventory(vendored, VUE / "crates/ruvue-build/src/ruvis-snapshot.sha256", SNAPSHOT):
        raise ValueError("Ruvis snapshot does not cover the committed source set")
    return dict(revision=REV, files=len(names), tree=run("git", "-C", repo, "rev-parse", REV + "^{tree}"))


def check_local_main(upstream):
    """Compare the declared source revisions with local branches, without fetching."""
    revisions = {}
    for name, repo, expected in (("ruvue", VUE, VUE_REV), ("ruvis", upstream, REV)):
        actual = run("git", "-C", repo, "rev-parse", "--verify", "refs/heads/main")
        if actual != expected:
            raise ValueError(f"{name} local main at {repo} is {actual}, expected {expected}")
        revisions[name] = actual
    return revisions


def metadata(manifest):
    platform = next(s.split()[1] for s in run("rustc", "-vV").splitlines() if s.startswith("host:"))
    return json.loads(run("cargo", "metadata", "--manifest-path", manifest, "--locked",
                          "--format-version", "1", "--filter-platform", platform))


def _sources(graph, renderer=None):
    # Each generated host has its own manifest and lockfile.
    packages = {}
    checkout = None
    vue = {}
    for pkg in graph["packages"]:
        name = pkg["name"]
        if re.fullmatch(r"ruvue-[0-9a-f]{32}", name) and pkg.get("id") in graph.get("workspace_members", []):
            continue  # Generated executable, not a library.
        if name == "ruvue" or name.startswith("ruvue-"):
            path = Path(pkg["manifest_path"]).resolve(strict=True)
            if name in vue or pkg["source"] is not None or path != VUE / "crates" / name / "Cargo.toml":
                raise ValueError(f"Unexpected Ruvue dependency {name} at {path}")
            vue[name] = str(path)
            continue
        if name != "ruvis" and not name.startswith("ruvis-"):
            continue
        if name in packages:
            raise ValueError(f"Duplicate dependency {name}")
        path = Path(pkg["manifest_path"]).resolve(strict=True)
        repo = path.parents[2]
        rel = "vendor/accesskit_windows" if name == "ruvis-accesskit-windows" else f"crates/{name}"
        if path != repo / rel / "Cargo.toml" or (checkout is not None and repo != checkout):
            raise ValueError(f"Mixed Ruvis sources at {path}")
        if pkg["source"] is not None:
            raise ValueError(f"Unexpected Cargo source for {name}: {pkg['source']}")
        if renderer is not None and repo / "crates/ruvis" != renderer.resolve(strict=True):
            raise ValueError(f"Unexpected host source for {name}: {path}")
        packages[name] = dict(manifest=str(path), source=pkg["source"], version=pkg["version"])
        checkout = repo
    if "ruvis" not in packages:
        raise ValueError("Missing Ruvis dependency")
    if "ruvue-runtime" not in vue:
        raise ValueError("Missing Ruvue runtime dependency")
    return checkout, packages, vue


def resolved(graph, renderer=None):
    checkout, packages, vue = _sources(graph, renderer)
    return dict(**check_checkout(checkout), packages=packages, ruvue_manifests=vue)


def verify_development(library):
    """Validate the same graph and snapshot concurrently, before executing Cargo builds."""
    from concurrent.futures import ThreadPoolExecutor

    initial = manifests()
    expected = VUE / "vendor/ruvis"
    with ThreadPoolExecutor(max_workers=1) as pool:
        graph = pool.submit(metadata, ROOT / "Cargo.toml")
        check_checkout(expected)
        data = graph.result()
        checkout, _, _ = _sources(data)
    if checkout != expected:
        raise ValueError(f"Unexpected development checkout {checkout}")
    if initial != manifests():
        raise ValueError("Workspace changed during verification")
    members = set(data["workspace_members"])
    packages = {p["id"]: p for p in data["packages"]}
    package, = [packages[k] for k in members if packages[k]["name"] == library]
    node = next(n for n in data["resolve"]["nodes"] if n["id"] == package["id"])
    if any((packages[d["pkg"]]["metadata"] or {}).get("ruvue") is not None for d in node["deps"]):
        return None
    path = Path(package["manifest_path"]).resolve(strict=True)
    rel = path.relative_to(ROOT)
    return dict(id=package["id"], manifest=str(path), member=rel.parent.as_posix(),
                version=package["version"], digest=initial[rel.as_posix()],
                workspace=initial["Cargo.toml"], lock=initial["Cargo.lock"])


def check_renderer(renderer):
    if str(renderer) == "git":
        return resolved(metadata(ROOT / "Cargo.toml"))
    renderer = Path(renderer).resolve(strict=True)
    if renderer != renderer.parents[1] / "crates/ruvis":
        raise ValueError(f"Invalid Ruvis path {renderer}")
    return check_checkout(renderer.parents[1])


def environment(renderer, base=None):
    check_renderer(renderer)
    env = (os.environ if base is None else base).copy()
    env.pop("RUVIS_PATH", None)
    cache = Path(env.get("RUVUE_CACHE_DIR") or ROOT / "target/rust/cache" / VUE_REV[:12]).resolve()
    if cache.name != REV:
        cache = cache / REV
    env["RUVUE_CACHE_DIR"] = str(cache)
    # Keep ICU build outputs with the target selected by the native host.
    env.pop("CARGO_BUILD_BUILD_DIR", None)
    env["CARGO_TARGET_DIR"] = str(cache / "cargo")
    if os.name == "nt":
        import check_cache
        check_cache.register(env)
    return env


def renderer_args(renderer):
    return [] if str(renderer) == "git" else ["--ruvis-path", renderer]


def renderer_path(renderer):
    """Resolve the renderer crate for source hashing and path-only commands."""
    if str(renderer) == "git":
        return VUE / "vendor/ruvis/crates/ruvis"
    return Path(renderer).resolve(strict=True)


def renderer_id(renderer):
    return SOURCE if str(renderer) == "git" else str(Path(renderer).resolve())


def run_native(renderer, trace, command, *, matrix=None, release=False):
    """Capture a tree or test, keeping failures for diagnosis without certifying them."""
    env = environment(renderer)
    cmd = [*command, "--engine", "native", *renderer_args(renderer)]
    if matrix is not None:
        jobs = json.loads(Path(matrix).read_bytes())
        cmd.extend(["--matrix", matrix])
    cmd.append("--json")
    if release:
        cmd.append("--release")
    proc = subprocess.run(cmd, capture_output=True, env=env)
    trace.write_bytes(proc.stdout)
    if proc.stderr:
        trace.with_suffix(".stderr.log").write_bytes(proc.stderr)
    if not proc.returncode:
        result = json.loads(proc.stdout)
        if not result.get("ok"):
            raise ValueError(f"Unsuccessful native capture at {trace}")
        if matrix is not None:
            cases = result["cases"]
            if ([case["id"] for case in cases] != [job["id"] for job in jobs]
                    or any(case["exitCode"] or not case["result"]["ok"] for case in cases)):
                raise ValueError(f"Incomplete native matrix at {trace}")
        elif "cases" in result:
            raise ValueError(f"Unexpected matrix in single capture at {trace}")
        record_hosts(result, renderer, env, trace.with_suffix(".pin.json"), trace)
    return proc


def run_matrix(cli, renderer, package, matrix, trace, *entry, release=False):
    """Run one native test matrix and retain its original trace and link evidence."""
    return run_native(renderer, trace, [cli, "test", "-p", package, *entry], matrix=matrix, release=release)


def check_host(executable, renderer, *, links=False, profile=None):
    exe = Path(executable).resolve(strict=True)
    manifest = exe.parent / "Cargo.toml"
    graph = metadata(manifest)
    info = resolved(graph, None if str(renderer) == "git" else Path(renderer))
    if links:
        from host_links import verify_links
        roots = {name: Path(p["manifest"]).parent for name, p in info["packages"].items()}
        roots.update({name: Path(path).parent for name, path in info["ruvue_manifests"].items()})
        for pkg in graph["packages"]:
            if pkg["name"] == "rufluent":
                path = Path(pkg["manifest_path"]).resolve(strict=True).parent
                if path != ROOT / "crates/rufluent" or "rufluent" in roots:
                    raise ValueError(f"Unexpected Rufluent source {path}")
                roots["rufluent"] = path
        info["artifacts"] = verify_links(exe, roots, profile=profile)
    if os.name == "nt":
        data = exe.with_name("icudtl.dat")
        if data.is_symlink() or not data.is_file() or not data.stat().st_size:
            raise ValueError(f"Missing host ICU data {data}")
        info["icu"] = digest(data)
    return dict(**info, executable=str(exe), sha256=digest(exe), manifest=digest(manifest),
                lock=digest(manifest.with_name("Cargo.lock")))


def record_hosts(result, renderer, env, receipt, trace):
    cache = Path(env["RUVUE_CACHE_DIR"])
    if cache.name != REV:
        raise ValueError("Unversioned Ruvis cache")
    records = {}
    for case in result.get("cases", [{"result": result}]):
        row = case["result"]
        exe = Path(row["executable"]).resolve(strict=True)
        if not exe.is_relative_to(cache):
            raise ValueError(f"Unversioned host location {exe}")
        build = row.get("hostCache") or {}
        if build.get("key", exe.parent.name) != exe.parent.name:
            raise ValueError(f"Unexpected host key for {exe}")
        profile = build.get("profile")
        info = records.get(str(exe)) or check_host(exe, renderer, links=True, profile=profile)
        if profile is not None and info["artifacts"]["profile"] != profile:
            raise ValueError(f"Mixed host profiles for {exe}")
        report = (row.get("toolchain") or {}).get("host") or {}
        if "icuData" in report and info.get("icu") != report["icuData"]["sha256"]:
            raise ValueError(f"ICU data does not match the host build {exe}")
        if str(exe) in records:
            continue
        mark = cache / "verified" / (exe.parent.name + ".json")
        # A cached executable needs the original build identity. Verify its
        # actual Cargo fingerprints again once per capture, even on reuse.
        if row.get("cached") is False:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(json.dumps(info, indent=2), encoding="utf-8")
        else:
            saved = json.loads(mark.read_bytes()) if mark.exists() else {}
            # Older markers recorded the host before link capture was added.
            # They still have to match every identity field and pass a live walk.
            expected = info if "artifacts" in saved else {k: v for k, v in info.items() if k != "artifacts"}
            if saved != expected:
                raise ValueError(f"Unverified cached host {exe}. Start with a fresh RUVUE_CACHE_DIR.")
        records[str(exe)] = info
    if not records:
        raise ValueError("Empty host matrix")
    receipt.write_text(json.dumps(dict(revision=REV, trace=digest(trace), hosts=records, linkSchema=1), indent=2),
                       encoding="utf-8")


def check_record(receipt, trace):
    data = json.loads(receipt.read_bytes())
    if data["revision"] != REV or data["trace"] != digest(trace) or not data["hosts"]:
        raise ValueError("Unverified or historical Ruvis capture")
    result = json.loads(trace.read_bytes())
    cases = result.get("cases", [{"result": result}])
    expected = {str(Path(row["result"]["executable"]).resolve()) for row in cases}
    if expected != set(data["hosts"]):
        raise ValueError("Host set does not match trace")
    for exe, info in data["hosts"].items():
        if "linkSchema" in data or "artifacts" in info:
            artifacts = info.get("artifacts", {})
            if (artifacts.get("sha256") != info["sha256"]
                    or data.get("linkSchema") != 1
                    or artifacts.get("profile") not in ("dev", "release")
                    or not {"ruvis", "ruvue-runtime"} <= artifacts.get("links", {}).keys()):
                raise ValueError("Incomplete or mismatched linked host evidence")
        if (info["revision"] != REV or info.get("ruvue") != VUE_REV or info.get("snapshot") != SNAPSHOT
                or info["executable"] != exe or "ruvis" not in info["packages"]
                or REV not in Path(exe).parts
                or (os.name == "nt" and len(info.get("icu", "")) != 64)
                or any(len(info[key]) != 64 for key in ("sha256", "lock", "manifest"))):
            raise ValueError("Mixed or incomplete Ruvis provenance")
        for pkg in info["packages"].values():
            if (pkg["source"] is not None
                    or Path(pkg["manifest"]).parents[2] != Path(info["checkout"])):
                raise ValueError("Unverified transitive Ruvis dependency")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", type=Path, default=Path("git"))
    parser.add_argument("--upstream", type=Path, help="Check bundled files against a Ruvis Git revision")
    parser.add_argument("--local-main", action="store_true",
                        help="Also require both pinned revisions to match their local main branches")
    parser.add_argument("--host", type=Path, action="append", default=[])
    parser.add_argument("--links", action="store_true", help="Verify retained local binary and linked rlibs")
    args = parser.parse_args()
    if args.links and not args.host:
        parser.error("--links requires --host")
    if args.local_main and not args.upstream:
        parser.error("--local-main requires --upstream")
    if args.local_main:
        check_local_main(args.upstream)
    workspace = resolved(metadata(ROOT / "Cargo.toml"))
    report = dict(workspace=workspace,
                  upstream=check_upstream(args.upstream) if args.upstream else None,
                  local=None if str(args.renderer) == "git" else check_renderer(args.renderer),
                  hosts=[check_host(exe, args.renderer, links=args.links) for exe in args.host])
    if args.local_main:
        report["localMain"] = check_local_main(args.upstream)
    print(json.dumps(report, indent=2))
