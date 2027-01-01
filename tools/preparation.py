"""Shared prepare protocol and workspace writer exclusion."""

import json
import os
import subprocess

from ruvis_pin import ROOT


def lock():
    marker = ROOT / "target/rust/preparing"
    marker.parent.mkdir(parents=True, exist_ok=True)
    global _writer
    _writer = marker.open("a+b")
    _writer.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(_writer.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(_writer, fcntl.LOCK_EX | fcntl.LOCK_NB)


def batch(cli, names):
    if not names:
        return {}
    args = [arg for name in names for arg in ("-p", name)]
    raw = subprocess.check_output([cli, "prepare", *args, "--json"], cwd=ROOT)
    data = json.loads(raw)
    rows = data["members"] if len(names) > 1 else [{"name": names[0], "result": data}]
    if not data["ok"] or [row["name"] for row in rows] != names:
        raise RuntimeError("Incomplete prepare batch")
    return {row["name"]: row["result"] for row in rows}
