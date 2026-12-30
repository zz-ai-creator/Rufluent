"""Share a native menu host across profiles and verify saved captures offline."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

import ruvis_pin


def selection_history(events):
    """React records each name and ordered selection as a separate string."""
    expected = []
    for event in events:
        match = re.fullmatch(r"([^=;,]+)=((?:[^=;,]+(?:,[^=;,]+)*)?);", event)
        if not match:
            raise ValueError(f"Invalid menu selection {event!r}")
        name, items = match.groups()
        expected.append({"name": "checkedValueChange", "args": [name, items.split(",") if items else []]})
    return {"assertEvents": expected}


def capture_options(argv):
    args = list(argv)
    source = None
    if "--recheck" in args:
        i = args.index("--recheck")
        source = Path(args[i + 1]).resolve(strict=True)
        del args[i:i + 2]
    return args, source


def capture_folder(source, prefix):
    output = Path(tempfile.mkdtemp(dir="target/rust", prefix=prefix + "-")).resolve()
    print(output, flush=True)
    return source or output, output


def scenario_file(folder, out, key, actions):
    path = folder / f"{key}.json"
    if folder == out:
        path.write_text(json.dumps(actions, indent=2), encoding="utf-8")
    elif actions != json.loads(path.read_bytes()):
        raise ValueError(f"Scenario changed for {key}")
    return str(path)


def fixture_file(folder, out, source):
    """Save one shared copy per auxiliary fixture, including the original bytes."""
    snapshot = folder / source.name
    raw = source.read_bytes()
    if folder == out:
        snapshot.write_bytes(raw)
        return snapshot
    # Earlier captures referenced the checkout directly. The receipt must still
    # authenticate that exact file, even when rechecking from another checkout.
    matrix = folder / f"matrix-{source.stem}.json"
    recorded = Path(json.loads(matrix.read_bytes())[0]["scenario"])
    if recorded != snapshot and recorded.parts[-3:] != ("examples", "menus", source.name):
        raise ValueError(f"Unexpected fixture path for {source.name}")
    if recorded.read_bytes() != raw:
        raise ValueError(f"Fixture changed for {source.name}")
    return recorded


def capture_tree(cli, renderer, entry, path, *, recheck):
    """Apply the matrix renderer and host checks to a supplemental menu tree."""
    receipt = path.with_suffix(".pin.json")
    checksum = path.with_suffix(".sha256")
    if recheck:
        ruvis_pin.check_record(receipt, path)
    else:
        env = ruvis_pin.environment(renderer)
        proc = subprocess.run([cli, "tree", "-p", "rufluent-menus", f"examples/menus/src/{entry}.rv",
                               "--engine", "native", *ruvis_pin.renderer_args(renderer), "--json"],
                              capture_output=True, env=env)
        path.write_bytes(proc.stdout)
        proc.check_returncode()
        checksum.write_bytes(hashlib.sha256(proc.stdout).hexdigest().encode("ascii"))
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != checksum.read_bytes().decode("ascii"):
        raise ValueError(f"Tree checksum mismatch for {path}")
    tree = json.loads(raw)
    if not tree["ok"] or tree["requiresVm"]:
        raise ValueError(f"Expected native menu tree for {entry}")
    if not recheck:
        ruvis_pin.record_hosts(tree, renderer, env, receipt, path)
    return tree


def capture(cli, renderer, entry, jobs, folder, out, suffix=""):
    matrix = folder / f"matrix{suffix}.json"
    trace = folder / f"matrix{suffix}.trace.json"
    receipt = folder / f"capture{suffix}.json"
    pin = folder / f"ruvis-pin{suffix}.json"
    if folder == out:
        env = ruvis_pin.environment(renderer)
        matrix.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
        proc = subprocess.run([cli, "test", "-p", *entry, "--engine", "native", *ruvis_pin.renderer_args(renderer), "--matrix", matrix, "--json"], capture_output=True, env=env)
        trace.write_bytes(proc.stdout)
        (out / f"matrix{suffix}.stderr.log").write_bytes(proc.stderr)
        if proc.returncode:
            raise RuntimeError(f"Native matrix failed. See {trace}")
    elif jobs != json.loads(matrix.read_bytes()):
        raise ValueError(f"Profile settings changed for {trace}")

    if folder != out:
        ruvis_pin.check_record(pin, trace)
    data = json.loads(trace.read_bytes())
    if not data["ok"]:
        raise RuntimeError(str(data.get("diagnostics"))[:500])
    files = {matrix, trace}
    shots = set()
    results = {}
    for job, case in zip(jobs, data["cases"], strict=True):
        key = job["id"]
        result = case["result"]
        if case["id"] != key or case["exitCode"] or key in results or not result["ok"]:
            raise RuntimeError(f"Invalid native result for {key}")
        scenario = Path(job["scenario"])
        files.add(scenario)
        actions = json.loads(scenario.read_bytes())
        steps = result["steps"]
        if result["requiresVm"] or result["behavior"] != "rust" or len(steps) != len(actions):
            raise ValueError(f"Unexpected execution mode or step count for {key}")
        for step, action in zip(steps, actions, strict=True):
            if not step["ok"] or step["action"] not in action:
                raise ValueError(f"Unexpected step in {key}: {action}")
            if "screenshot" in action:
                path = Path(action["screenshot"])
                if path in shots:
                    raise ValueError(f"Duplicate capture {path}")
                shots.add(path)
        if folder == out:
            (out / f"{key}.trace.json").write_text(json.dumps(result), encoding="utf-8")
        results[key] = steps

    evidence = dict(entry=entry, renderer=ruvis_pin.renderer_id(renderer), cli=hashlib.sha256(cli.read_bytes()).hexdigest(),
                    files={str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files | shots)})
    if folder == out:
        ruvis_pin.record_hosts(data, renderer, env, pin, trace)
        receipt.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    elif evidence != json.loads(receipt.read_bytes()):
        raise ValueError(f"Capture or tool identity changed for {trace}")
    return results
