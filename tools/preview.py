"""Reuse CLI-built offline previews for one immutable matrix, with fresh UI state per run."""
import json
import os
from pathlib import Path
import subprocess

from evidence import digest

_builds = {}


def fingerprint(entry):
    files = [*Path(entry).parent.glob("*.ruvue"), *Path("crates/rufluent").rglob("*.ruvue"), *Path("crates/rufluent/components").rglob("*.css")]
    return {str(p):digest(p) for p in files}


def options(command):
    args = iter(command[3:])
    result = {"command":command[1]}
    for arg in args:
        if arg == "--json":
            continue
        if arg not in ("--backend","--ruvis-path","--engine","--scenario","--output","--theme","--scale","--motion","--advance-ms"):
            raise ValueError("Unsupported replay flag: "+arg)
        value = next(args)
        if arg=="--advance-ms":
            result["advanceMs"] = int(value)
        else:
            result[arg[2:]] = float(value) if arg=="--scale" else value
    return result


def run(command, **kwargs):
    """Reuse an immutable host only for commands it was built to handle."""
    if os.environ.get("RUFLUENT_REUSE_PREVIEW")!="1":
        return subprocess.run(command,**kwargs)
    opts = options(command)
    if opts.pop("backend")!="ruvis" or command[1] not in ("test","tree","render"):
        raise ValueError("Only offline Ruvis previews can be replayed")
    entry = command[2]
    key = (command[0],entry,opts.pop("ruvis-path"),opts.pop("engine","quickjs"))
    # Tree/render hosts can lack the event recorder required by test scenarios.
    key = (*key, command[1] == "test")
    files = fingerprint(entry)
    if key not in _builds:
        result = subprocess.run(command,**kwargs)
        if result.returncode:
            return result
        first = json.loads(result.stdout)
        if not first["ok"]:
            return result
        binary = Path(first["executable"]).resolve(strict=True)
        if not binary.is_relative_to(Path("target/ruvue").resolve()):
            raise ValueError("Preview must be built under the workspace target")
        if files != fingerprint(entry):
            raise RuntimeError("Component changed during build")
        _builds[key] = (binary,digest(binary),files,first["engine"])
        return result
    binary,expected,inputs,engine = _builds[key]
    if files!=inputs or digest(binary)!=expected:
        raise RuntimeError("Preview or component changed during replay")
    result = subprocess.run([str(binary),json.dumps(opts)],**kwargs)
    if result.returncode:
        raise RuntimeError(result.stderr)
    data = json.loads(result.stdout)
    # The executable returns only the preview payload. Require evidence of the requested action.
    if opts["command"]=="test":
        scenario = json.loads(Path(opts["scenario"]).read_text(encoding="utf8"))
        actions = scenario if isinstance(scenario,list) else scenario["steps"]
        passed = bool(actions) and [step["action"] for step in data["steps"]] == [
            next(iter(step)) for step in actions] and all(step["ok"] for step in data["steps"])
    elif opts["command"]=="tree":
        passed = bool(data["elements"])
    else:
        passed = Path(opts["output"]).is_file() and "width" in data and "height" in data
    if not passed and "diagnostics" not in data:
        raise RuntimeError(f"Incomplete {command[1]} response: {list(data)}")
    data.update(ok=passed and data.get("ok",True),engine=engine,previewSha256=expected)
    return subprocess.CompletedProcess(result.args,result.returncode,json.dumps(data),result.stderr)
