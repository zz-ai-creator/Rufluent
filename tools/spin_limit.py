"""Compare limit requests while pressed, after release and after leaving."""
import argparse
import json
from pathlib import Path
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Assertions required")


def scenario(reference, release, leave):
    up, down = [244, 192], [244, 208]
    ref = json.loads((reference / f"{release}.json").read_bytes())
    assert ref["version"] == "9.75.0" and not ref.get("realtime") and ref["release"] == release
    assert ref.get("leaveFirst", False) == leave
    assert [r[2] for r in ref["requests"][:2]] == [4, 3]
    log = ref["log"]
    edge, = [i for i, row in enumerate(log) if row[1] == "pointerup"]
    assert log[edge][0] == release + (500 if leave else 0)
    held = [4, 3] + [r[2] for r in log[:edge] if r[1] == "request"]
    complete = [r[2] for r in ref["requests"]]
    assert complete == [4, 3] + [r[2] for r in log if r[1] == "request"]
    steps = [{"pointerMove": down}, {"pointerDown": down}, {"advanceMs": 301},
             {"pointerUp": down}, {"advanceMs": 500}, {"pointerMove": up},
             {"pointerDown": up}, {"advanceMs": release}, {"tree": True},
             {"pointerUp": up}, {"advanceMs": 1200 - release}, {"tree": True},
             {"pointerMove": [6, 6]}, {"advanceMs": 500}, {"tree": True}]
    if leave:
        assert ref["held"] == ref["left"] == len(complete)
        assert held == complete
        steps[9:] = [{"pointerMove": [6, 6]}, {"advanceMs": 500}, {"tree": True},
                     {"pointerUp": [6, 6]}, {"advanceMs": 500}, {"tree": True}]
    return steps, [held, complete, complete]


def score(key, result, leave, wanted_histories, report):
    assert result["behavior"] == "rust"
    assert not result["requiresVm"]
    assert len(result["steps"]) == 15 and all(s["ok"] for s in result["steps"])
    histories = []
    for step in result["steps"]:
        if step["action"] != "tree":
            continue
        text, = [e["text"] for e in step["elements"] if (e.get("text") or "").startswith("Limit ")]
        assert text.endswith(",|end")
        histories.append([float(v) for v in text[6:-5].split(",")])
    assert histories[-2] == histories[-1], "timer continued after mouseleave"
    report["cases"][key] = histories
    stages = ("pressed", "left", "released") if leave else ("pressed", "released", "left")
    for stage, actual, wanted in zip(stages, histories, wanted_histories, strict=True):
        if actual != wanted:
            report["issues"].append([key, stage, actual, wanted])
    print(key, [len(h) for h in histories])


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--leave-first", action="store_true")
    mode.add_argument("--with-leave", type=Path, metavar="REFERENCE",
                      help="Include the leave-first traces in this host invocation")
    flags, argv = parser.parse_known_args()
    matrix = VisualMatrix("spins", argv, prefix="spin-limit")
    report = matrix.report
    plans = [(matrix.args.reference, flags.leave_first)]
    if flags.with_leave:
        plans.append((flags.with_leave, True))
    expected = {}
    for reference, leave in plans:
        for release in ((150, 600, 1200) if leave else (150, 600)):
            key = f"leave-{release}" if leave and flags.with_leave else str(release)
            steps, histories = scenario(reference, release, leave)
            matrix.add(key, "light", 1, steps)
            expected[key] = (leave, histories)

    for key, result in matrix.run().items():
        leave, wanted_histories = expected[key]
        score(key, result, leave, wanted_histories, report)
    matrix.finish()
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
