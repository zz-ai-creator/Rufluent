"""Compare controlled and local spin holds on one page per theme and scale.

Pass the CLI, renderer and spin_hold_models.cjs output directory. Repeat
--recheck to rescore multiple captures without compiling or opening a window.
"""
from collections import Counter
from pathlib import Path
from time import perf_counter
import argparse
import json
import math
import sys
import tempfile

from PIL import Image, ImageChops

from gallery_pixels import regions
from gallery_regions import collect
from spin_semantics import validate
from visual_matrix import VisualMatrix, digest

SOURCE = Path("examples/spins/src/HoldModel.rv")
FIELD = SOURCE.with_name("HoldField.rv")
SPIN = Path("crates/rufluent/src/RSpinButton.rv")
TICKS = [149, 151, 249, 251, 299, 301, 449, 451, 533, 535, 600]
STAGES = ["before", "down", *(f"held-{ms}" for ms in TICKS), "release", "wait", "leave"]
TIMES = [0, 0, *TICKS, 600, 1100, 1600]


def load(path):
    return json.loads(path.read_bytes())


def requests_from(text):
    """The fixture appends a comma after every finite numeric request."""
    if text == "[]":
        return []
    if not isinstance(text, str) or not text.startswith("[") or not text.endswith(",]"):
        raise ValueError("Invalid request trace")
    values = [float(v) for v in text[1:-2].split(",")]
    if not all(map(math.isfinite, values)):
        raise ValueError("Non-finite request")
    return values


def plan(root, key, ref, names):
    assert not ref["errors"] and list(ref["cases"]) == names
    actions, samples = [], []
    actions.append({"screenshot": (root / (key + "-initial.png")).as_posix()})
    for i, (name, item) in enumerate(ref["cases"].items()):
        point = item["point"]
        assert point == [201, (40 if name in ("Down", "Floor") else 24) + 44*i]
        previous = []
        for attempt, press in enumerate(item["presses"], 1):
            rows = press["rows"]
            assert [r["stage"] for r in rows] == STAGES
            assert [r["ms"] for r in rows] == TIMES
            assert [r["value"] for r in press["requests"]] == rows[-1]["requests"]
            if rows[0]["requests"]:
                raise ValueError(f"Nonempty history before pressing {name}")
            actions.append({"pointerMove": point})
            for j, row in enumerate(rows):
                stage = row["stage"]
                if stage == "down":
                    actions.append({"pointerDown": point})
                elif stage == "release":
                    actions.append({"pointerUp": point})
                elif stage == "leave":
                    actions.extend([{"pointerMove": [6, 6]}, {"advanceMs": 500}])
                elif stage != "before":
                    actions.append({"advanceMs": TIMES[j] - TIMES[j-1]})
                buttons = stage in ("before", "down", "held-151", "held-301", "held-600",
                                    "release", "wait", "leave")
                samples.append((len(actions), name, attempt, row, previous + row["requests"], buttons))
                actions.extend([{"inspect": name}, {"inspect": name + " requests"}])
                if buttons:
                    actions.extend([{"inspect": name + " up"}, {"inspect": name + " down"}])
            previous.extend(rows[-1]["requests"])
    actions.append({"screenshot": (root / (key + "-final.png")).as_posix()})
    assert len(samples) == 31 * len(STAGES)
    return actions, samples


def edges(box):
    x, y = box["x"], box["y"]
    return x, y, x + box["width"], y + box["height"]


def compare_frames(matrix, record, ref, key, scale, result):
    for phase in ("initial", "final"):
        frame = ref["frames"][phase]
        web = record.parent / (key + "-" + phase + ".png")
        assert frame["file"] == web.name and frame["hashes"] == [digest(web)] * 5
        with Image.open(web) as a, Image.open(matrix.root / web.name) as b:
            assert a.size == b.size == (320*scale, 1176*scale)
            r, g, blue = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r, g), blue)
        zones = matrix.regions(web, scale, record, f"/frames/{phase}/hashes")
        recorded, skipped = collect(frame, *diff.size, scale)
        assert not skipped and len(recorded) == 26*5
        zones.extend(recorded)
        scores = result["frames"][phase] = {}
        viewport = sum(diff.histogram()[9:])
        scores["viewport"] = [viewport, diff.getextrema()[1]]
        if viewport * 100 > diff.width * diff.height:
            matrix.report["issues"].append([key, phase, "viewport", "pixels", viewport])
        for item in regions({"regions": zones, "scale": scale}, diff):
            scores[item["name"]] = [item["over8"], item["peak"]]
            if item["flagged"]:
                matrix.report["issues"].append([key, phase, item["name"], "pixels", item["over8"]])


def compare(matrix, data, record, ref, key, scale, actions, samples):
    steps = data["steps"]
    assert data["engine"] == "native" and data["backend"] == "ruvis"
    assert data["entry"].replace(chr(92), "/") == SOURCE.as_posix()
    assert data["execution"] == "rust-view"
    assert not data["requiresVm"] and data["behavior"] == "rust" and data["ok"]
    assert [next(iter(a)) for a in actions] == [s["action"] for s in steps]
    assert all(s["ok"] for s in steps)
    result = matrix.report["cases"][key] = dict(steps=len(steps), samples=len(samples),
                                                frames={}, rows={}, maxEdge=0, afterRelease=[])
    compare_frames(matrix, record, ref, key, scale, result)
    boxes = {r["name"]: r for r in ref["frames"]["initial"]["rows"]}
    for index, name, attempt, row, expected, buttons in samples:
        editor, log = steps[index:index+2]
        assert editor["semantics"]["name"] == name and editor["semantics"]["role"] == "SpinButton"
        stage = row["stage"]
        case = f"{name}-{attempt}"
        states = result["rows"].setdefault(case, {})
        issues = matrix.report["issues"]
        if log["label"] != name + " requests":
            raise ValueError("Request log belongs to another control")
        requests = requests_from(log["text"])
        sem = editor["semantics"]
        validate(sem)
        assert sem["valueMin"] == 1 and sem["valueMax"] == row["parent"]["max"]
        assert sem["required"] == row["parent"]["required"]
        assert sem["focused"] == (row["focus"] == name)
        actual = dict(display=sem["value"], raw=sem["ariaValueNow"], requests=requests)
        want = dict(display=row["display"], raw=row["raw"], requests=expected)
        entries = [(editor, "editor")]
        if buttons:
            pair = steps[index+2:index+4]
            assert all(s["semantics"]["role"] == "Button" for s in pair)
            assert [s["semantics"]["name"] for s in pair] == [name+" up", name+" down"]
            actual["disabled"] = [s["semantics"]["disabled"] for s in pair]
            want["disabled"] = row["disabled"]
            actual["focused"] = [s["semantics"]["focused"] for s in pair]
            want["focused"] = [s["semantics"]["name"] == row["focus"] for s in pair]
            entries.extend(zip(pair, ("up", "down")))
        for entry, label in entries:
            error = max(abs(a-b) for a, b in zip(edges(entry["layoutBounds"]), edges(boxes[name][label])))
            result["maxEdge"] = max(error, result["maxEdge"])
            if error > 1:
                issues.append([key, case, stage, label + " bounds", error])
        for field, value in want.items():
            if actual[field] != value:
                issues.append([key, case, stage, field, actual[field], value])
        states[stage] = actual
        if stage in ("wait", "leave") and requests != states["release"]["requests"]:
            result["afterRelease"].append([case, stage])
            issues.append([key, case, stage, "request after release"])


def run(args, saved):
    argv = [str(args.cli), str(args.renderer), str(args.reference)]
    if saved is not None:
        argv.extend(["--recheck", str(saved)])
    matrix = VisualMatrix("spins", argv, prefix="spin-holds")
    if saved is not None and (matrix.args.recheck is None or matrix.root != saved):
        raise ValueError("Expected offline review")
    source_root = Path.cwd()
    if args.archived_sources:
        if saved is None or saved.parent.name != "rust" or saved.parent.parent.name != "target":
            raise ValueError("Expected an archived workspace under target/rust")
        source_root = saved.parents[2]
        # VisualMatrix checks the entry file against the current checkout too.
        if digest(source_root / SOURCE) != digest(SOURCE):
            raise ValueError("Use a checkout with the same HoldModel entry")
    plan_file = args.reference / "plan.json"
    specs = load(plan_file)
    assert specs["version"] == "9.75.0" and specs["ticks"] == TICKS
    names = [case["name"] for case in specs["cases"]]
    assert len(set(names)) == len(names) == 26
    source = args.reference / "source.cjs"
    assert specs["script"] == digest(source) == digest(Path(__file__).with_name("reference") / "spin_hold_models.cjs")
    refs = [source, plan_file]
    jobs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            record = args.reference / (key+".json")
            ref = load(record)
            counts = [len(item["presses"]) for item in ref["cases"].values()]
            assert counts == [s["times"] for s in specs["cases"]]
            assert (ref["version"], ref["theme"], ref["scale"]) == (specs["version"], theme, scale)
            refs.extend([record, *(args.reference / (key+"-"+s+".png") for s in ("initial", "final"))])
            actions, samples = plan(matrix.root, key, ref, names)
            matrix.add(key, theme, scale, actions, "reduce")
            jobs[key] = (record, ref, key, scale, actions, samples)

    def inputs():
        return {"browser": {p.name: digest(p) for p in refs},
                "native": {p.as_posix(): digest(source_root / p) for p in (SOURCE, FIELD, SPIN)}}

    pins = inputs()
    if saved is not None and load(saved / "inputs.json") != pins:
        raise ValueError("Saved inputs differ from this workspace or browser reference")
    traces = matrix.run(source=SOURCE)
    for key, data in traces.items():
        compare(matrix, data, *jobs[key])
    if inputs() != pins:
        raise ValueError("Inputs changed during comparison")
    (matrix.out / "inputs.json").write_text(json.dumps(pins, indent=2), encoding="utf8")
    issues = matrix.report["issues"]
    totals = dict(profiles=len(traces), steps=sum(len(x[4]) for x in jobs.values()),
                  samples=sum(len(x[5]) for x in jobs.values()), presses=sum(
                      len(case["rows"]) for case in matrix.report["cases"].values()),
                  images=len(matrix.pairs), regions=sum(len(p["regions"]) for p in matrix.pairs),
                  afterRelease=sum(len(case["afterRelease"]) for case in matrix.report["cases"].values()),
                  differences=len(issues), fields=dict(Counter(row[3] for row in issues)))
    matrix.report["totals"] = totals
    matrix.finish()
    if saved is not None:
        original = load(saved / "report.json")
        if any(matrix.report[k] != original[k] for k in ("cases", "issues", "totals", "cli")):
            raise ValueError("Rescored data does not reproduce the saved report")
    return dict(workspace=str(source_root), component=pins["native"][SPIN.as_posix()],
                report=str(matrix.out / "report.json"), sha256=digest(matrix.out / "report.json"),
                totals=totals, exit=int(bool(issues)))


def main():
    if not __debug__:
        print("Assertions must be enabled", file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--recheck", type=Path, action="append")
    parser.add_argument("--archived-sources", action="store_true",
                        help="Verify each saved control and fixture against its original workspace")
    args = parser.parse_args()
    if args.archived_sources and not args.recheck:
        parser.error("--archived-sources requires --recheck")
    jobs = list(dict.fromkeys(p.resolve() for p in (args.recheck or []))) or [None]
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="hold-batch-")).resolve()
    print(out, flush=True)
    start = perf_counter()
    rows = []
    for path in jobs:
        try:
            row = run(args, path)
        except (OSError, RuntimeError, KeyError, ValueError, TypeError, IndexError, AssertionError) as error:
            row = dict(exit=2, error=f"{type(error).__name__}: {error}")
        rows.append(dict(source=str(path) if path else None, **row))
        print(row, flush=True)
    code = max(row["exit"] for row in rows)
    batch = dict(scorer=digest(Path(__file__)), results=rows, exit=code, seconds=perf_counter()-start)
    (out / "report.json").write_text(json.dumps(batch, indent=2), encoding="utf8")
    return code


if __name__ == "__main__":
    sys.exit(main())
