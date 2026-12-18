"""Build isolated Label examples through the public package."""
from pathlib import Path
import shutil


def project(entry, engine):
    out = Path("target") / ("label-" + entry.stem.lower() + "-" + engine)
    (out/"src").mkdir(parents=True, exist_ok=True)
    for source in (entry, entry.with_name("Labels.ruvue"), entry.parent/"src/lib.rs"):
        shutil.copyfile(source, out/source.relative_to(entry.parent))
    manifest = out/"Cargo.toml"
    manifest.write_bytes(entry.with_name("Cargo.toml").read_bytes().replace(b"App.ruvue", entry.name.encode()))
    return out, manifest
