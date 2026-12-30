"""Compare controlled clocks at each spin bound, with document capture."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys

from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")

SOURCE = "examples/spins/src/Limits.rv"
sequences = ("release-150", "release-600", "leave-600", "leave-1200")
identities = list(itertools.product(("Upper", "Lower"), ("center", "edge"), sequences))


def scenario(case):
    point = case["point"]
    leave, duration = case["sequence"].split("-")
    leave = leave == "leave"
    duration = int(duration)
    exit_point = [6, 6]
    up = {"pointerUp": exit_point if leave else point}
    out = {"pointerMove": exit_point}
    actions = [{"pointerDown": point}, {"advanceMs": duration}, out if leave else up,
               {"advanceMs": 500 if leave else 1200-duration}, up if leave else out, {"advanceMs": 500}]
    steps = [{"pointerMove": point}]
    for action in actions:
        steps.extend([action, {"tree": True}])
    return steps


def baseline(case):
    rows = case["rows"]
    name = case["name"]
    sequence = case["sequence"]
    point = case["point"]
    box = case["box"]
    edge = case["hit"] == "edge"
    assert point == [box["x"] + (2 if edge else box["width"]/2), box["y"] + box["height"]/2]
    leave = sequence.startswith("leave")
    duration = int(sequence.split("-")[1])
    second = duration+500 if leave else 1200
    stages = ["down", "held", "left" if leave else "released", "waited", "released" if leave else "left", "settled"]
    assert [s["stage"] for s in rows] == stages
    assert [s["ms"] for s in rows] == [0, duration, duration, second, second, second+500]
    first = rows[1]["requests"]
    assert len(first) == {150: 1, 600: 3, 1200: 9}[duration]
    assert rows[2]["requests"] == first and rows[3]["requests"] == rows[4]["requests"] == rows[5]["requests"]
    final = rows[5]["requests"]
    assert all(entry[0] == name for entry in final)
    limit = 5 if name == "Upper" else 3
    assert [entry[1] for entry in final] == [4] + [limit] * (len(final)-1)
    assert len(final)-len(first) == (6 if sequence == "release-600" else 0)
    events = rows[5]["events"]
    assert all(r["events"] == events[:len(r["events"])] for r in rows)
    assert all(r["requests"] == final[:len(r["requests"])] for r in rows)
    assert [e["type"] for e in events[:2]] == ["pointerdown", "mousedown"]
    up, = [e for e in events if e["type"] == "pointerup"]
    assert [up["x"], up["y"]] == ([6, 6] if leave else point)
    assert up["hit"] == ("outside" if leave else "button" if edge else "child")
    assert up["disabled"] == (sequence == "release-600")
    assert sum(e["type"] == "mouseup" for e in events) == int(sequence != "release-600")
    return rows


def text(tree, prefix):
    value, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
    assert value.endswith(".")
    return value[len(prefix):-1]


def read_tree(tree, case):
    name = case["name"]
    label = name + (" up" if name == "Upper" else " down")
    editor, = [n for n in tree if n["role"] == "SpinButton" and n["label"] == name]
    button, = [n for n in tree if n["role"] == "Button" and n["label"] == label]
    events = []
    for raw in text(tree, "Capture ").split("|"):
        if raw:
            kind, x, y, target, disabled, hit = raw.split(":")
            assert disabled in ("true", "false")
            events.append(dict(type=kind, x=float(x), y=float(y), button=target,
                               disabled=disabled == "true", hit=hit))
    requests = []
    for raw in text(tree, "Requests ").split("|"):
        if raw:
            who, value = raw.split(":")
            requests.append([who, float(value)])
    return dict(value=editor["selection"]["display"], disabled=button["disabled"], box=button["bounds"],
                requests=requests, events=events)


def compare(trees, case, key, issues):
    result = []
    old_events, old_native = [], []
    for tree, row in zip(trees, baseline(case), strict=True):
        stage = row["stage"]
        reading = read_tree(tree, case)
        events = [{k: event[k] for k in ("type", "x", "y", "button", "disabled", "hit")} for event in row["events"]]
        assert events[:len(old_events)] == old_events and reading["events"][:len(old_native)] == old_native
        reference = dict(value=row["value"], disabled=row["disabled"], requests=[r[:2] for r in row["requests"]])
        for field, expected in reference.items():
            if reading[field] != expected:
                issues.append([key, stage, field, reading[field], expected])
        # Compare each captured event once at the checkpoint of first observation.
        actual, expected = reading["events"][len(old_native):], events[len(old_events):]
        if actual != expected:
            issues.append([key, stage, "events", actual, expected])
        if any(abs(reading["box"][k]-case["box"][k]) > .5 for k in ("x", "y", "width", "height")):
            issues.append([key, stage, "box", reading["box"], case["box"]])
        old_events, old_native = events, reading["events"]
        result.append(dict(stage=stage, **reading))
    assert result[-1]["requests"] == result[-2]["requests"], "repeat continued after release and leave"
    return result


def plans(reference, *, hashes=None):
    """Yield all profiles in the original browser case order."""
    for theme, scale in itertools.product(("light", "dark"), (1, 2)):
        profile = f"{theme}-{scale}"
        raw = (Path(reference) / f"{profile}.json").read_bytes()
        if hashes is not None:
            hashes[profile] = hashlib.sha256(raw).hexdigest()
        source = json.loads(raw)
        assert source["version"] == "9.75.0" and source["browser"]
        assert (source["theme"], source["scale"]) == (theme, scale)
        for identity, case in zip(identities, source["cases"], strict=True):
            assert identity == (case["name"], case["hit"], case["sequence"])
            baseline(case)
            key = profile + "-" + "-".join(identity)
            yield key, theme, scale, scenario(case), case


def release_check(rows, reference):
    """Check the entire request history from just before pointerUp to settled."""
    edge, = [i for i, row in enumerate(rows) if row["stage"] == "released"]

    def quiet(samples):
        before = samples[edge-1]["requests"]
        return all(row["requests"] == before for row in samples[edge:])

    at_release = all(sum(e["type"] == "pointerup" for e in row["events"]) == int(i >= edge)
                     for i, row in enumerate(rows))
    return dict(releaseIndex=edge, pointerUpAtRelease=at_release,
                nativeQuiet=quiet(rows), referenceQuiet=quiet(reference),
                nativeCounts=[len(row["requests"]) for row in rows],
                referenceCounts=[len(row["requests"]) for row in reference])


def score(data, key, case, report):
    assert data["ok"] and data["behavior"] == "rust" and not data["requiresVm"]
    steps = data["steps"]
    assert len(steps) == 13 and all(s["ok"] for s in steps)
    assert [s["action"] for s in steps] == [next(iter(a)) for a in scenario(case)]
    trees = [s["elements"] for s in steps if s["action"] == "tree"]
    rows = compare(trees, case, key, report["issues"])
    report["cases"][key] = rows
    return release_check(rows, case["rows"])


def legacy_results(matrix):
    if (matrix.root / "capture.json").exists():
        raise ValueError("Use --recheck for a matrix with a capture receipt")
    if matrix.jobs != json.loads((matrix.root / "matrix.json").read_bytes()):
        raise ValueError("Legacy variant settings changed")
    trace = json.loads((matrix.root / "trace.json").read_bytes())
    assert trace["ok"], str(trace.get("diagnostics"))[:500]
    results = {}
    for job, case in zip(matrix.jobs, trace["cases"], strict=True):
        assert case["id"] == job["id"] and case["exitCode"] == 0
        results[job["id"]] = case["result"]
    return results


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    saved = parser.add_mutually_exclusive_group()
    saved.add_argument("--legacy", type=Path, help="Rescore an original matrix without a capture receipt")
    saved.add_argument("--recheck", type=Path, help="Rescore a saved VisualMatrix capture")
    flags, argv = parser.parse_known_args()
    if flags.legacy or flags.recheck:
        argv += ["--recheck", str(flags.legacy or flags.recheck)]
    matrix = VisualMatrix("spins", argv, prefix="spin-limits")
    refs, hashes = {}, {}
    for key, theme, scale, steps, case in plans(matrix.args.reference, hashes=hashes):
        matrix.add(key, theme, scale, steps)
        refs[key] = case
    data = legacy_results(matrix) if flags.legacy else matrix.run(source=SOURCE)
    report = matrix.report
    checks = {key: score(data[key], key, case, report) for key, case in refs.items()}
    # Keep the native release safety diagnostic separate from strict browser parity.
    release = dict(references=hashes, cases=checks,
                   unsafe=[k for k, v in checks.items() if not (v["nativeQuiet"] and v["pointerUpAtRelease"])],
                   referenceContinued=[k for k, v in checks.items() if not v["referenceQuiet"]])
    if flags.recheck and release != json.loads((matrix.root / "release.json").read_bytes()):
        raise ValueError("Reference or release diagnostic changed")
    if flags.legacy or flags.recheck:
        original = json.loads((matrix.root / "report.json").read_bytes())
        if any(report[k] != original[k] for k in ("cli", "cases", "issues")):
            raise ValueError("Saved limits report differs")
    (matrix.out / "release.json").write_text(json.dumps(release, indent=2), encoding="utf-8")
    matrix.finish()
    print(len(report["cases"]), "cases", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, AssertionError, IndexError, TypeError, KeyError, ValueError, RuntimeError) as exc:
        print("Incomplete SpinButton limits evidence:", repr(exc), file=sys.stderr)
        raise SystemExit(2)
