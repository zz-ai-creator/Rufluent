"""Isolated Windows tests for the shared verification environment."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import check_cache as cache
import ruvis_pin


@unittest.skipUnless(sys.platform == "win32", "Windows cache")
class Policy(unittest.TestCase):
    def setUp(self):
        cache.STATE.parent.mkdir(exist_ok=True, parents=True)
        root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=cache.STATE.parent)))
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(root)))
        self.enterContext(patch.object(cache, "STATE", root / "state"))
        self.pool = cache.base() / "sample" / ruvis_pin.REV
        self.group = cache.STATE / "sample" / ruvis_pin.REV
        d = self.pool / "ruvis/cargo/debug"
        self.obj = d / "incremental/sample-1234567890abc/s-abc-xyz-123/dep-graph.bin"
        self.keep = d / "build/sample/out/libsample.rlib"
        host = self.pool / "hosts" / ("a" * 32)
        self.app = host / "app.exe"
        self.lock = host / "build.lock"
        self.record = self.pool / "verified" / (host.name + ".json")
        for p in [self.obj, self.keep, self.app, self.lock, self.record, self.pool / ".ruvue-cache.lock",
                  d / ".cargo-lock", d / ("ruvue-" + host.name + ".exe")]:
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(b"sample")
        self.record.write_text(json.dumps(dict(revision=ruvis_pin.REV, executable=str(self.app),
                                               sha256=cache.digest(self.app))))

    def end(self, code=0):
        self.group.mkdir(exist_ok=True, parents=True)
        (self.group / "test.running").touch()
        cache.finish(self.pool, "test", code)

    def test_failed_then_success(self):
        self.end(2)
        self.end()
        self.assertTrue(self.obj.exists())

    def test_busy(self):
        self.group.mkdir(exist_ok=True, parents=True)
        (self.group / "other.running").touch()
        self.end()
        self.assertTrue(self.obj.exists())
        (self.group / "other.running").unlink()
        with self.lock.open("rb"):
            self.end()
        self.assertTrue(self.obj.exists())

    def test_evidence(self):
        self.app.write_bytes(b"changed")
        self.end()
        self.assertTrue(self.obj.exists())

    def test_unknown_file(self):
        self.obj.with_name("failure.log").touch()
        self.end()
        self.assertTrue(self.obj.exists())

    def test_hardlink_budget(self):
        f = self.pool / "large.bin"
        before = cache.usage()
        f.write_bytes(b"x" * 65536)
        f.with_suffix(".copy").hardlink_to(f)
        self.assertEqual(cache.usage() - before, 65536)

    def test_external(self):
        cache.register({"RUVUE_CACHE_DIR": str(self.pool.parents[2] / "other")})
        self.assertFalse(cache.STATE.exists())

    def test_shared_entry(self):
        self.shared_entry(0)

    def test_shared_failure(self):
        self.shared_entry(3)

    def shared_entry(self, code):
        # Run the real watcher with an isolated copy of the policy module.
        tools = self.pool.parents[2] / "sandbox/tools"
        tools.mkdir(parents=True)
        (tools / "check_cache.py").write_bytes(Path(cache.__file__).read_bytes())
        sibling = cache.base() / "other"
        sibling.mkdir()
        (sibling / "proof").write_bytes(b"x" * 4096)
        script = """
import os,sys
sys.path.insert(0,sys.argv[1])
import check_cache,ruvis_pin
check_cache.LIMIT=2048
ruvis_pin.check_renderer=lambda _:None
try:
    ruvis_pin.environment('git',dict(RUVUE_CACHE_DIR=sys.argv[2]))
except RuntimeError as exc:
    assert "capacity reached" in str(exc)
else:
    raise AssertionError("sibling usage ignored")
check_cache.LIMIT=1024**2
env=ruvis_pin.environment('git',dict(RUVUE_CACHE_DIR=sys.argv[2]))
assert len(check_cache.WATCHERS)==1
sys.exit(int(sys.argv[3]))
"""
        proc = subprocess.run([sys.executable, "-B", "-c", script, str(tools),
                               str(self.pool.parent), str(code)], cwd=Path(__file__).parent)
        self.assertEqual(proc.returncode, code)
        for _ in range(100):
            if (tools.parent / "target/check-cache/history.jsonl").exists():
                break
            time.sleep(.05)
        data = json.loads((tools.parent / "target/check-cache/history.jsonl").read_text())
        self.assertEqual(data["exit"], code)
        self.assertEqual(self.obj.exists(), bool(code))
        for p in [self.app, self.keep, self.record, sibling / "proof"]:
            self.assertTrue(p.exists())
