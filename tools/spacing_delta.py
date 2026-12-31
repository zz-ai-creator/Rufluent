"""Compare saved pointer-driven spacing runs at fixed coordinates, without rescoring regions."""
import argparse
from collections import Counter
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageChops

from spacing_matrix import MODES, samples, switch_misses
from visual_matrix import digest


def read(path):
    return json.loads(path.read_bytes())


def mask(reference, native):
    if native.size != reference.size:
        raise ValueError("Frame dimensions changed")
    r, g, b = ImageChops.difference(reference.convert("RGB"), native.convert("RGB")).split()
    return ImageChops.lighter(r, ImageChops.lighter(g, b)).point(lambda v: 255 if v > 8 else 0)


def compare(reference, before, after):
    """Count positions once per frame, including those outside named or overlapping regions."""
    previous, current = mask(reference, before), mask(reference, after)
    added = ImageChops.subtract(current, previous)
    old, new, extra = (m.histogram()[255] for m in (previous, current, added))
    return dict(before=old, after=new, added=extra, remaining=new - extra,
                removed=old - new + extra, added_bounds=added.getbbox())


def inputs(root, reference, modes, names):
    matrix = SimpleNamespace(root=root, args=SimpleNamespace(reference=reference))
    jobs = read(root / "matrix.json")
    trace = read(root / "trace.json")
    keys = [f"{theme}-{scale}" for theme in ("light", "dark") for scale in (1, 2)]
    assert trace["ok"] and [case["id"] for case in trace["cases"]] == keys
    entry = trace["cases"][0]["result"]["entry"]
    frames = {}
    for key, job, case in zip(keys, jobs, trace["cases"], strict=True):
        theme, scale = key.split("-")
        scenario = root / (key + ".json")
        assert job["id"] == key and job["theme"] == theme and job["scale"] == int(scale)
        assert job["motion"] == "reduce" and Path(job["scenario"]).resolve() == scenario
        _, actions, rows = samples(matrix, key, names, (), None, modes)
        assert read(scenario) == actions
        result = case["result"]
        assert result["entry"] == entry and result["engine"] == "native" and result["backend"] == "ruvis"
        assert case["exitCode"] == 0 and result["ok"] and result["behavior"] == "rust"
        assert not result["requiresVm"] and all(s["ok"] for s in result["steps"])
        assert [list(a) for a in actions] == [[s["action"]] for s in result["steps"]]
        assert not switch_misses(actions, result["steps"], modes)
        for web, _ in rows:
            frames[web.name] = digest(root / web.name)
    capture = root / "capture.json"
    receipt = read(capture) if capture.exists() else None
    hashes = {name: digest(root / name) for name in ("matrix.json", "trace.json", *(k + ".json" for k in keys))}
    if receipt is not None and receipt["hashes"] != {**hashes, **frames}:
        raise ValueError(f"Saved capture changed in {root}")
    return dict(entry=entry, frames=frames, inputs=hashes, capture=digest(capture) if receipt is not None else None,
                source=receipt.get("source") if receipt is not None else None,
                variants=[{k: v for k, v in job.items() if k != "scenario"} for job in jobs])


def schema(reference, extra_modes):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    modes = [*MODES[:-1], *extra_modes, MODES[-1]]
    if len(set(modes)) != len(modes) or any(Path(m).name != m or not m for m in modes):
        raise ValueError("Invalid or duplicate spacing mode")
    names = [r["name"] for r in read(reference / "light-1.json")["states"][0]["rows"]]
    assert names and len(set(names)) == len(names)
    return modes, names


def audit(reference, before, after, extra_modes=()):
    modes, names = schema(reference, extra_modes)
    first, second = (inputs(p.resolve(), reference, modes, names) for p in (before, after))
    if first["entry"] != second["entry"]:
        raise ValueError("Different spacing entries")
    if first["capture"] and second["capture"] and first["source"] != second["source"]:
        raise ValueError("Spacing entry changed")
    assert first["variants"] == second["variants"] and first["frames"].keys() == second["frames"].keys()
    frames = {}
    totals = Counter()
    for name in first["frames"]:
        with Image.open(reference / name) as web, Image.open(before / name) as old, Image.open(after / name) as new:
            delta = compare(web, old, new)
        frames[name] = dict(reference=digest(reference / name), **delta)
        totals.update({k: v for k, v in delta.items() if k != "added_bounds"})
    records = {job["id"]: digest(reference / (job["id"] + ".json")) for job in first["variants"]}
    return dict(diagnostic_only=True, records=records, before=first, after=second, frames=frames, totals=dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "before", "after"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--extra-mode", action="append", default=[], help="State inserted before restore")
    args = parser.parse_args()
    print(json.dumps(audit(args.reference, args.before, args.after, args.extra_mode), indent=2))
