"""Prepare Rust view factories in dependency order, using local checkouts."""
import argparse
import re
import sys
import os
from pathlib import Path
import json
import subprocess
import tomllib

sys.dont_write_bytecode = True
import ruvis_pin
from preparation import batch, lock

root = Path(__file__).resolve().parents[1]
args = argparse.ArgumentParser()
args.add_argument("cli", type=Path, help="Ruvue executable built from the adjacent checkout")
args.add_argument("--affected", nargs="+", type=Path, metavar="FILE",
                  help="Refresh library .rv or .css edits, their consumers and stale factory references")
options = args.parse_args()
cli = options.cli.resolve(strict=True)
os.chdir(root)
lock()
scratch = root / "target" / "rust"
subprocess.run(["git", "check-ignore", "-q", "target/rust/tmp/probe"], check=True)
for name, folder in {
    "TEMP": "tmp", "TMP": "tmp", "TMPDIR": "tmp", "RUVUE_CACHE_DIR": "cache",
    "CARGO_TARGET_DIR": "out", "CARGO_BUILD_BUILD_DIR": "build", "CARGO_HOME": "cargo",
}.items():
    path = Path(os.environ.get(name, scratch / folder)) if name == "CARGO_HOME" else scratch / folder
    if not path.resolve().is_relative_to((root / "target").resolve()):
        path = scratch / folder
    path.mkdir(parents=True, exist_ok=True)
    os.environ[name] = str(path.resolve())
renderer = "git"
metadata = ruvis_pin.metadata(root / "Cargo.toml")
workspace = ruvis_pin.resolved(metadata)
print("ruvis", workspace["revision"])
os.environ.update(ruvis_pin.environment(renderer))
for package, checkout in (("ruvue", "Ruvue"), ("ruvue-runtime", "Ruvue")):
    actual = [Path(p["manifest_path"]).resolve() for p in metadata["packages"] if p["name"] == package]
    expected = root.parent / checkout / "crates" / package / "Cargo.toml"
    if actual != [expected.resolve(strict=True)]:
        raise RuntimeError(f"Unexpected {package} source {actual}")
    print(package, subprocess.check_output(["git","-C",str(root.parent / checkout),"rev-parse","HEAD"], text=True).strip())
members = tomllib.loads((root / "Cargo.toml").read_text())["workspace"]["members"]
kit = "crates/rufluent"
inputs = ruvis_pin.preparation_inputs(cli)
selected = None
previous = scratch / "ruvis-pin.json"
if options.affected:
    receipt = json.loads(previous.read_bytes()) if previous.is_file() else {}
    if receipt.get("workspace") != workspace or any(receipt.get(k) != v for k, v in inputs.items()):
        args.error("Changed workspace, CLI or Cargo inputs require full preparation before --affected.")
    from style_consumers import impact
    change = impact(root, options.affected)
    if not change["direct"] and not change["packages"]:
        args.error("No known consumers. Run the full preparation.")
    selected = set(change["packages"])


def factories():
    source = (root / kit / "ruvue-generated/views.rs").read_bytes()
    names = set(re.findall(rb"pub const (__factory_[0-9a-f]{64})\b", source))
    if not names:
        raise RuntimeError("No generated library factories found")
    return names


def needs_refresh(member, available):
    source = root / member / "target/ruvue/dynamic.rs"
    if not source.is_file():
        return True
    references = set(re.findall(rb"rufluent::views::(__factory_\w+)", source.read_bytes()))
    return not references or not references.issubset(available)


# An interrupted write must not authorize the next partial preparation.
previous.unlink(missing_ok=True)
(scratch / "dev-inputs.json").unlink(missing_ok=True)


def generate(names):
    for name, data in batch(cli, names).items():
        (scratch / (name + ".json")).write_text(json.dumps(data), encoding="utf8")
        print("Prepared", name)


pending = []
consumers = []
for member in [kit, *(m for m in members if m != kit)]:
    package = tomllib.loads((root / member / "Cargo.toml").read_text())["package"]
    name = package["name"]
    if "ruvue" not in package.get("metadata", {}):
        continue
    if member != kit:
        consumers.append(member)
        if selected is not None and name not in selected and not needs_refresh(member, available):
            continue
    if member == kit and selected is not None:
        generate([name])
        available = factories()
    else:
        pending.append(name)

generate(pending)
if selected is not None:
    current = factories()
    stale = [m for m in consumers if needs_refresh(m, current)]
    if stale:
        raise RuntimeError(f"Unresolved generated factory references in {stale}")
    print(f"Verified generated references in {len(consumers)} consumers")

if ruvis_pin.check_renderer(renderer) != workspace or ruvis_pin.preparation_inputs(cli) != inputs:
    raise RuntimeError("Workspace or compiler changed during preparation")
previous.write_text(json.dumps(
    dict(workspace=workspace, **inputs, consumers=consumers),
    indent=2), encoding="utf-8")
