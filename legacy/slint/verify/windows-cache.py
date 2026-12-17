"""Exercise renderer preparation in a disposable Cargo home."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]


def snapshot(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).digest()
            for p in folder.rglob("*") if p.is_file()}


with tempfile.TemporaryDirectory() as name:
    work = Path(name)
    tools = work / "tools"
    tools.mkdir()
    for source in ("windows-lcd.py", "windows-grid.rs"):
        shutil.copy2(root / "tools" / source, tools)
    home = work / "cargo"
    output = work / ".local/windows-lcd"
    command = [sys.executable, "-I", "tools/windows-lcd.py"]
    env = dict(os.environ, CARGO_HOME="cargo", CARGO_NET_RETRY="1")
    subprocess.run(command, cwd=work, env=env, check=True, timeout=120)
    archives = sorted(home.glob("registry/cache/*/*.crate"))
    assert len(archives) == 3, archives
    baseline = snapshot(output)
    assert all((output / a.stem / "Cargo.toml").is_file() for a in archives)

    env["CARGO_NET_OFFLINE"] = "true"
    subprocess.run(command, cwd=work, env=env, check=True, timeout=30)
    assert snapshot(output) == baseline
    archives[0].write_bytes(b"invalid archive")
    result = subprocess.run(command, cwd=work, env=env, capture_output=True, timeout=30)
    assert result.returncode and b"Checksum mismatch" in result.stderr, result.stderr
    assert snapshot(output) == baseline
    print("Empty cache, offline reuse and corrupt archive rejection passed")
