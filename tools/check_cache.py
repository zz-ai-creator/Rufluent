"""Windows policy for external RufluentChecks pools only. Never prune link evidence."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager, ExitStack

LIMIT = 32 * 1024**3
WATCHERS = {}
STATE = Path(__file__).resolve().parents[1] / "target" / "check-cache"
SESSION = re.compile(r"s-[a-z0-9]+-[a-z0-9]+-[a-z0-9]+")
OBJECT = re.compile(r"(?:[a-z0-9_-]+\.o|metadata\.rmeta|dep-graph\.bin|query-cache\.bin|work-products\.bin)")


def base():
    return Path(os.environ["LOCALAPPDATA"]) / "RufluentChecks"


def plain(path):
    if path.lstat().st_file_attributes & 1024:
        raise ValueError(f"Reparse point: {path}")


def eligible(path):
    return (path.parent.parent == base()
            and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", path.parent.name)
            and re.fullmatch("[a-f0-9]{40}", path.name))


def usage():
    # Charge small files conservatively. Only open large files for NTFS file IDs.
    seen = set()
    total = 0
    pending = [base()]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                if info.st_file_attributes & 1024:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                else:
                    if info.st_size >= 65536:
                        stat = os.lstat(entry.path)
                        key = (stat.st_dev, stat.st_ino)
                        if stat.st_ino and key in seen:
                            continue
                        seen.add(key)
                    total += info.st_size
    return total


@contextmanager
def guard():
    import msvcrt
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "policy.lock").open("a+b") as handle:
        msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def exclusive(path, stack):
    plain(path)
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateFileW.restype = ctypes.c_void_p
    h = api.CreateFileW(str(path), -2147483648, 0, None, 3, 0, None)
    if h == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    stack.callback(api.CloseHandle, ctypes.c_void_p(h))


def digest(path):
    plain(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prune(pool):
    if not eligible(pool):
        raise ValueError("Unexpected cache location")
    debug = pool / "ruvis/cargo/debug"
    root = debug / "incremental"
    for path in [*reversed(root.parents), root, pool / "hosts", pool / "verified"]:
        plain(path)
    with ExitStack() as stack:
        exclusive(pool / ".ruvue-cache.lock", stack)
        exclusive(debug / ".cargo-lock", stack)
        for lock in debug.glob(".cargo-*-lock"):
            exclusive(lock, stack)
        hosts = list((pool / "hosts").iterdir())
        if not hosts:
            raise ValueError("No verified hosts")
        for host in hosts:
            plain(host)
            if not re.fullmatch("[a-f0-9]{32}", host.name):
                raise ValueError("Unexpected host")
            exclusive(host / "build.lock", stack)
            record = pool / "verified" / (host.name + ".json")
            plain(record)
            data = json.loads(record.read_bytes())
            app = host / "app.exe"
            exe = debug / ("ruvue-" + host.name + ".exe")
            if (data["revision"] != pool.name or Path(data["executable"]) != app
                    or digest(app) != data["sha256"] or digest(exe) != data["sha256"]):
                raise ValueError("Host mismatch")
        removed = 0
        for crate in root.iterdir():
            plain(crate)
            if not re.fullmatch(r"\w+-[a-z0-9]{10,16}", crate.name) or not crate.is_dir():
                continue
            for session in crate.iterdir():
                plain(session)
                if not SESSION.fullmatch(session.name) or not session.is_dir():
                    continue
                files = list(session.iterdir())
                for item in files:
                    plain(item)
                if not all(OBJECT.fullmatch(f.name) and f.is_file() and f.stat().st_nlink == 1
                           for f in files):
                    continue
                for f in sorted(files, key=lambda x: x.name != "dep-graph.bin"):
                    size = f.stat().st_size
                    f.unlink()
                    removed += size
        return removed


def finish(pool, token, code):
    with guard():
        group = STATE / pool.parent.name / pool.name
        if not eligible(pool) or not re.fullmatch("[a-z0-9]+", token):
            return
        marker = group / (token + ".running")
        if not marker.is_file():
            return
        result = dict(time=time.time(), pool=str(pool), exit=code, removed=0)
        if code:
            result["skip"] = "failed validation"
            marker.rename(marker.with_suffix(".failed"))
        else:
            marker.unlink()
            if any(group.glob("*.running")) or any(group.glob("*.failed")):
                result["skip"] = "active or failed validation"
            else:
                try:
                    result["removed"] = prune(pool)
                except (OSError, ValueError, TypeError, KeyError) as error:
                    result["skip"] = str(error)
        with (STATE / "history.jsonl").open("a", encoding="utf8") as stream:
            print(json.dumps(result), file=stream)


def watch(pid, pool, token):
    # Use the actual process exit code, including SystemExit and unhandled exceptions.
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.OpenProcess.restype = ctypes.c_void_p
    handle = api.OpenProcess(0x101000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    handle = ctypes.c_void_p(handle)
    try:
        print("ready", flush=True)
        if api.WaitForSingleObject(handle, -1) != 0:
            return
        code = ctypes.c_ulong()
        if api.GetExitCodeProcess(handle, ctypes.byref(code)):
            finish(pool, token, code.value)
    finally:
        api.CloseHandle(handle)


def register(env):
    if sys.platform != "win32" or not os.environ.get("LOCALAPPDATA"):
        return
    pool = Path(env["RUVUE_CACHE_DIR"])
    if not eligible(pool):
        if pool.is_relative_to(base()):
            raise ValueError("Expected RufluentChecks/<job>/<revision>")
        return
    if pool not in WATCHERS:
        try:
            for path in [*reversed(pool.parents), pool]:
                if path.exists() or path.is_symlink():
                    plain(path)
            for attempt in range(3):
                try:
                    size = usage() if base().exists() else 0
                    break
                except FileNotFoundError:
                    if attempt == 2:
                        raise
            if size >= LIMIT:
                raise RuntimeError(
                    f"RufluentChecks capacity reached ({size} / {LIMIT} bytes). "
                    "New validation paused. Preserve evidence and review cache usage."
                )
            with guard():
                group = STATE / pool.parent.name / pool.name
                group.mkdir(parents=True, exist_ok=True)
                token = uuid.uuid4().hex
                (group / (token + ".running")).touch(exist_ok=False)
            proc = subprocess.Popen(
                [sys.executable, "-B", str(Path(__file__).resolve()), str(os.getpid()), str(pool), token],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            with proc.stdout:
                if proc.stdout.readline().strip() != b"ready":
                    raise OSError("Cache watcher unavailable")
            WATCHERS[pool] = proc
        except (OSError, ValueError) as error:
            raise RuntimeError(f"Cannot safely register RufluentChecks validation: {error}") from error


if __name__ == "__main__":
    watch(int(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
