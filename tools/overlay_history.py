"""Recheck pre-matrix Rust dialog and popover captures without launching a host."""
import hashlib
import json
from pathlib import Path


def _read(path):
    return json.loads(path.read_bytes())


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_profiles(folder, out, entry, jobs, suffix=""):
    """Only explicit legacy rechecks may use these individual trace files."""
    if folder == out or (folder / ("matrix" + suffix + ".json")).exists():
        raise ValueError("Expected a pre-matrix capture directory")
    old = _read(folder / "report.json")
    files = {folder / "report.json"}
    pngs = set()
    records = {}
    expected = Path(entry[1]) if len(entry) > 1 else Path("examples") / entry[0].removeprefix("rufluent-") / "src/App.rv"
    for job in jobs:
        key = job["id"]
        trace = folder / (key + ".trace.json")
        scenario = Path(job["scenario"])
        files.update((scenario, trace))
        raw = _read(trace)
        if not raw["ok"] or raw["behavior"] != "rust" or raw["requiresVm"] or raw["engine"] != "native":
            raise ValueError(f"Unexpected execution for {trace}")
        actual = Path(raw["entry"].replace("\\", "/"))
        if ".." in actual.parts or (actual != expected and not (
            actual.is_absolute() and actual.parts[-len(expected.parts):] == expected.parts
        )):
            raise ValueError(f"Wrong fixture for {trace}")
        for action, result in zip(_read(scenario), raw["steps"], strict=True):
            if not result["ok"] or set(action) != {result["action"]}:
                raise ValueError(f"Invalid step for {trace}")
            if "screenshot" in action:
                path = Path(action["screenshot"])
                if path.parent != folder or path in pngs:
                    raise ValueError(f"Unexpected capture {path}")
                pngs.add(path)
        if key in records:
            raise ValueError(f"Duplicate profile {key}")
        records[key] = raw["steps"]
    if not suffix and pngs != set(folder.glob("*.png")):
        raise ValueError("Incomplete screenshot inventory")
    receipt = dict(originalCli=old["cli"], recordedHostsVerified=False, entry=entry,
                   files={str(p): _digest(p) for p in sorted(files | pngs)})
    (out / ("legacy" + suffix + ".json")).write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return records
