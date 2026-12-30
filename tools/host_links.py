"""Check the Cargo artifacts retained by a local Ruvue host build."""
import hashlib
import json
from pathlib import Path
import re
import tomllib


def _hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _one(paths, description):
    found = list(paths)
    if len(found) != 1:
        raise ValueError(f"Expected one {description}, got {found}")
    return found[0]


def _inputs(path, base=Path(".")):
    # Rust dep-info uses Make escaping for spaces, independent of the platform.
    with path.open(encoding="utf-8") as handle:
        _, sep, files = handle.readline().partition(": ")
    if not sep:
        raise ValueError(f"Invalid dep-info file {path}")
    return {(base / s.replace("\\ ", " ").removeprefix("\\\\?\\")).resolve()
            for s in re.split(r"(?<!\\) +", files.strip()) if s}


def verify_links(executable: Path, roots: dict[str, Path], *, profile=None):
    """Follow the selected binary's Cargo dependency fingerprints to the actual rlibs.

    This check requires the retained build directory, including Cargo's
    per-unit fingerprint files. A lockfile or an arbitrary matching rlib in
    the same cache cannot identify the code used to build a specific host.
    """
    try:
        return _verify(executable.resolve(strict=True), roots, profile)
    except (OSError, KeyError, IndexError, TypeError, OverflowError) as error:
        raise ValueError(f"Incomplete build evidence for {executable}: {error}") from error


def _verify(exe, roots, requested):
    host = exe.parent
    manifest = tomllib.loads((host / "Cargo.toml").read_text(encoding="utf-8"))
    name = manifest["package"]["name"]
    if not re.fullmatch(r"ruvue-[0-9a-f]{32}", name) or name != f"ruvue-{host.name}":
        raise ValueError(f"Unexpected generated package {name}")
    digest = _hash(exe)
    cargo = host.parent.parent / "ruvis/cargo"
    profiles = {"dev": cargo / "debug", "release": cargo / "release"}
    candidates = ((key, path / (name + exe.suffix)) for key, path in profiles.items()
                  if requested is None or requested == key)
    profile, compiled = _one(((key, path) for key, path in candidates
                              if path.is_file() and _hash(path) == digest),
                             f"matching Cargo host for {exe}")
    build = compiled.parent / "build"
    units = (build / name).glob("*/fingerprint/bin-*.json")
    unit = _one((p for p in units
                 if any(_hash(f) == digest for f in (p.parents[1] / "out").glob("*" + exe.suffix)
                        if f.is_file() and f.stat().st_size == exe.stat().st_size)),
                f"matching {name} binary fingerprint")
    deps = _inputs(compiled.with_suffix(".d"), host)
    links = {}
    # Cargo names build directories after packages, but the dependency
    # fingerprint and lib-*.json use the Rust library target name.
    packages = {}
    for package, root in roots.items():
        spec = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))
        target = spec.get("lib", {}).get("name", package.replace("-", "_"))
        if (spec["package"]["name"] != package or not re.fullmatch(r"[a-zA-Z_]\w*", target)
                or target in packages):
            raise ValueError(f"Invalid or ambiguous library {target} in {package}")
        packages[target] = package
    # Rust previews can expose a generated library target in the host's
    # own package. Its name can be a user-selected alias of the public API.
    facade = manifest.get("lib")
    if facade and (facade.get("path") != "ruvue_api.rs"
                   or not re.fullmatch(r"[a-zA-Z_]\w*", facade["name"])
                   or facade["name"] in packages
                   or facade["name"].replace("_", "-") in roots):
        raise ValueError("Unexpected generated API target")

    def walk(parent):
        for _, crate, _, raw in json.loads(parent.read_bytes())["deps"]:
            generated = facade and parent == unit and crate == facade["name"]
            if not generated and crate not in packages:
                if crate.startswith(("ruvue", "ruvis", "rufluent")):
                    raise ValueError(f"Unexpected linked crate {crate}")
                continue
            pkg = crate.replace("_", "-") if generated else packages[crate]
            # Cargo records the dependency hash as a u64 in the parent and
            # writes its little-endian bytes as hex next to the child's JSON.
            expected = raw.to_bytes(8, "little").hex()
            if pkg in links:
                if links[pkg]["fingerprint"] != expected:
                    raise ValueError(f"Multiple linked versions of {pkg}")
                continue
            candidates = (build / (name if generated else pkg)).glob(f"*/fingerprint/lib-{crate}.json")
            child = _one((p for p in candidates
                          if p.with_suffix("").read_text().strip() == expected),
                         f"{pkg} fingerprint {expected}")
            out = child.parents[1] / "out"
            rlib = _one(out.glob("*.rlib"), f"{pkg} rlib")
            depfile = _one(out.glob("*.d"), f"{pkg} dep-info")
            root = host if generated else roots[pkg].resolve(strict=True)
            sources = _inputs(depfile, root)
            local = {p for p in sources if p.is_relative_to(root)}
            if generated and (sources != {host / "ruvue_api.rs"} or (host / "ruvue_api.rs").is_symlink()):
                raise ValueError("Unexpected API facade source")
            if ((not generated and root / "src/lib.rs" not in local) or not local <= deps
                    or any(not p.is_file() for p in local)
                    or any(f"/crates/{pkg}/src/" in p.as_posix() and not p.is_relative_to(root)
                           for p in sources | deps)):
                raise ValueError(f"Unexpected linked source for {pkg} at {root}")
            links[pkg] = dict(fingerprint=expected, source=str(root), inputs=len(local),
                              artifact=str(rlib), sha256=_hash(rlib), depInfo=_hash(depfile))
            if generated:
                links[pkg]["generatedApi"] = _hash(host / "ruvue_api.rs")
            walk(child)

    walk(unit)
    if facade and facade["name"].replace("_", "-") not in links:
        raise ValueError("Missing generated API library")
    if not {"ruvis", "ruvue-runtime"} <= links.keys() or roots.keys() - links.keys():
        raise ValueError(f"Missing host dependencies, expected {sorted(roots)}, got {sorted(links)}")
    return dict(sha256=digest, profile=profile, artifact=str(compiled), fingerprintJson=_hash(unit),
                depInfo=_hash(compiled.with_suffix(".d")), links=links)
