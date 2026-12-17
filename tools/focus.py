"""Build an isolated Rust rendering probe without changing workspace dependencies."""
import json
from pathlib import Path
import subprocess
import sys

probe = sys.argv[2] if len(sys.argv)>2 else "focus"
if probe not in ("focus","editor","activation"):
    raise ValueError("Choose focus, editor or activation")
crate = Path(sys.argv[1]).resolve()
if (crate / "crates/ruvis/Cargo.toml").is_file():
    crate = crate / "crates/ruvis"
out = Path("target") / (probe+"-probe")
out.mkdir(parents=True, exist_ok=True)
manifest = out / "Cargo.toml"
manifest.write_text("""[workspace]
[package]
name = "ruvis-""" + probe + """-probe"
version = "0.0.0"
edition = "2024"
publish = false

[[bin]]
name = "probe"
path = "../../examples/probes/""" + probe + """.rs"

[dependencies]
ruvis = { features = ["ui"], path = """ + json.dumps(crate.as_posix()) + " }\n")
result = subprocess.run(["cargo", "run", "--quiet", "--manifest-path", str(manifest),
                "--target-dir", "target/ruvue/ruvis/cargo"], timeout=240)
sys.exit(result.returncode)
