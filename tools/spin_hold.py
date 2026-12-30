"""Compare repeat, release and leave with React under two independent clocks."""
import argparse
import json
from pathlib import Path
import sys

from spin_limit import scenario, score
from visual_matrix import VisualMatrix, digest

if not __debug__:
    raise RuntimeError("Assertions required")


def plan(theme, scale, timers, pointer):
    key = f"{theme}-{scale}"
    native, moved = [json.loads((folder / f"{key}.json").read_bytes()) for folder in (timers, pointer)]
    assert native["browser"] == moved["browser"]
    assert not native["pointerClock"] and moved["pointerClock"]
    rows = moved["rows"]
    leave = next(i for i, row in enumerate(rows) if "pointerMove" in row["action"])
    common = rows[:leave] + rows[leave+2:]
    common[leave] = dict(common[leave], action=native["rows"][leave]["action"])
    assert common == native["rows"]
    assert len(rows) == 56 and len(rows[40]["requests"]) == 12
    assert [r[2] for r in rows[40]["requests"] if r[0]=="Rejected"] == [3.25,3.5,3.75]
    actions = []
    for row in rows:
        actions.extend([row["action"], {"inspect":row["label"]}])
        requests = "".join(f"{r[2]}," for r in row["requests"] if r[0]=="Rejected")
        if requests and len(requests.split(",")) <= 4:
            actions.append({"assertVisible": f"Trace {requests}|end"})
    # Observe the two actual request histories across the final quiet period.
    assert rows[-1]["action"] == {"advanceMs": 500} and "pointerUp" in rows[-2]["action"]
    assert actions[-2] == rows[-1]["action"]
    actions.insert(-2, {"tree": True})
    actions.append({"tree": True})
    return key, rows, actions


def compare(key, rows, actions, data, report):
    assert [s["action"] for s in data["steps"]] == [next(iter(a)) for a in actions]
    assert data["ok"] and data["execution"] == report["execution"]
    assert not data["requiresVm"] and data["behavior"]=="rust"
    assert len(data["steps"]) == len(actions) and all(step["ok"] for step in data["steps"])
    inspected = [step["semantics"] for step in data["steps"] if step["action"]=="inspect"]
    for index, (row, sem) in enumerate(zip(rows, inspected, strict=True)):
        actual = [sem["name"],sem["role"],sem["value"],sem["valueNow"]]
        expected = [row["label"],"SpinButton",row["value"],float(row["now"])]
        if actual != expected:
            report["issues"].append([key,index,actual,expected])
    snapshots = [step["elements"] for step in data["steps"] if step["action"] == "tree"]
    assert len(snapshots) == 2
    histories = {}
    for name, prefix in (("Rejected", "Trace "), ("Limit", "Limit ")):
        readings = []
        for elements in snapshots:
            text, = [e["text"] for e in elements if (e.get("text") or "").startswith(prefix)
                     and e["text"].endswith(",|end")]
            readings.append([float(v) for v in text[len(prefix):-len(",|end")].split(",")])
        expected = [[r[2] for r in row["requests"] if r[0] == name] for row in rows[-2:]]
        assert expected[0] == expected[1]
        histories[name] = readings
        if readings[0] != readings[1]:
            report["issues"].append([key, name, "quiet period", *readings])
        if readings[1] != expected[1]:
            report["issues"].append([key, name, "requests", readings[1], expected[1]])
    report["cases"][key] = {"steps":len(actions),"inspected":len(inspected),"histories":histories}
    print(key, len(actions), len(report["issues"]), flush=True)


def nested_plan(path, theme, scale):
    ref = json.loads(path.read_bytes())
    assert ref["version"] == "9.75.0" and ref["theme"] == theme and ref["scale"] == scale
    rows = ref["rows"]
    point = rows[0]["action"]["pointerDown"]
    expected = []
    for times in ([299,301,1337,1339,1341,1343,1345,1347,1349,1351,1361,1363,1401], [299,301]):
        expected.append({"pointerDown":point})
        expected.extend({"advanceMs":t - prior} for prior, t in zip([0, *times[:-1]], times, strict=True))
        expected.extend([{"pointerUp":point}, {"advanceMs":500}])
    assert [row["action"] for row in rows] == expected
    assert all(r[0:2] == ["Rejected", "mousedown"] and r[3] is None for row in rows for r in row["requests"])
    assert len(rows[13]["requests"]) > 24
    for index in (14, 19):
        assert rows[index - 1]["requests"] == rows[index]["requests"] == rows[index + 1]["requests"]
    actions = [step for row in rows for step in (row["action"], {"inspect":"Rejected"}, {"tree":True})]
    return rows, actions, digest(path)


def compare_nested(key, plan, data, report):
    rows, actions, reference = plan
    steps = data["steps"]
    assert data["ok"] and data["execution"] == report["execution"]
    assert not data["requiresVm"] and data["behavior"] == "rust"
    assert all(s["ok"] for s in steps)
    assert [s["action"] for s in steps] == [next(iter(a)) for a in actions]
    counts = []
    for i, row in enumerate(rows):
        sem = steps[3*i + 1]["semantics"]
        elements = steps[3*i + 2]["elements"]
        text, = [e["text"] for e in elements if (e.get("text") or "").startswith("Trace ")
                 and e["text"].endswith(",|end")]
        requests = [float(v) for v in text[len("Trace "):-len(",|end")].split(",")]
        counts.append(len(requests))
        actual = [sem["name"], sem["role"], sem["value"], sem["valueNow"], requests]
        expected = ["Rejected", "SpinButton", row["value"], float(row["now"]), [r[2] for r in row["requests"]]]
        if actual != expected:
            report["issues"].append([key, i, actual, expected])
    report["cases"][key] = dict(steps=len(steps), reference=reference, counts=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli")
    parser.add_argument("renderer")
    parser.add_argument("timers", type=Path)
    parser.add_argument("pointer", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--with-limit", type=Path, metavar="REFERENCE")
    parser.add_argument("--nested", type=Path, help="Include long presses from reference/spin_nested.cjs")
    saved = parser.add_mutually_exclusive_group()
    saved.add_argument("--recheck", type=Path, help="Rescore a saved matrix")
    saved.add_argument("--legacy", type=Path, help="Rescore four older hold traces against their saved report")
    args = parser.parse_args()
    if args.legacy and (args.with_limit or args.nested):
        parser.error("Legacy captures contain only the four hold profiles")
    argv = [args.cli, args.renderer, str(args.timers)]
    if args.recheck or args.legacy:
        argv += ["--recheck", str(args.recheck or args.legacy)]
    matrix = VisualMatrix("spins", argv, prefix="spin-hold")
    report = dict(execution="static-rust" if args.release else "rust-view", cli=matrix.report["cli"],
                  cases={}, issues=[])
    hold, limits, nested = {}, {}, {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key, rows, actions = plan(theme, scale, args.timers, args.pointer)
            matrix.add(key, theme, scale, actions)
            hold[key] = (rows, actions)
            if args.nested:
                long_key = "nested-" + key
                nested[long_key] = nested_plan(args.nested / f"{key}.json", theme, scale)
                matrix.add(long_key, theme, scale, nested[long_key][1])
    if args.with_limit:
        for release in (150, 600):
            steps, expected = scenario(args.with_limit, release, False)
            matrix.add(str(release), "light", 1, steps)
            limits[str(release)] = expected
    if args.legacy:
        if (matrix.root / "capture.json").exists():
            parser.error("Use --recheck for a matrix with a capture receipt")
        results = {k: json.loads((matrix.root / f"{k}.trace.json").read_bytes()) for k in hold}
    else:
        results = matrix.run(release=args.release)
    for key, (rows, actions) in hold.items():
        compare(key, rows, actions, results[key], report)
    for key, case in nested.items():
        compare_nested(key, case, results[key], report)
    if args.legacy and report != json.loads((matrix.root / "report.json").read_bytes()):
        raise ValueError("Legacy hold report differs")
    limit = dict(cli=report["cli"], cases={}, issues=[])
    for key, expected in limits.items():
        assert results[key]["execution"] == report["execution"]
        score(key, results[key], False, expected, limit)
    if limits:
        (matrix.out / "spin_limit.json").write_text(json.dumps(limit, indent=2), encoding="utf8")
    (matrix.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return int(bool(report["issues"] or limit["issues"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, AssertionError, IndexError, TypeError, KeyError, ValueError, RuntimeError) as exc:
        print("Incomplete SpinButton evidence:", repr(exc), file=sys.stderr)
        raise SystemExit(2)
