"""Group SpinButton callback checks around press, repeat, release and leave.

Run on the original App.rv with the same actions as spin_hold and spin_limit.
Only the reads are new. A browser mismatch still exits 1 even when the native
control correctly stops requesting updates after release.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import spin_hold
import spin_limit
from visual_matrix import VisualMatrix, digest


def instrument(rows, actions):
    """Keep every original assertion and remember which tree reads to remove."""
    observed, offsets = [], []
    for action in actions:
        observed.append(action)
        if "inspect" in action:
            row = rows[len(offsets)]
            assert action["inspect"] == row["label"] and observed[-2] == row["action"]
            offsets.append(len(observed))
            observed.append({"tree": True})
    assert len(offsets) == len(rows)
    return observed, offsets


def history(elements, prefix):
    text, = [item["text"] for item in elements
             if (item.get("text") or "").startswith(prefix) and item["text"].endswith("|end")]
    field = text[len(prefix):-4]
    if not field:
        return []
    if not field.endswith(","):
        raise ValueError(f"Malformed callback log {text}")
    values = [float(v) for v in field[:-1].split(",")]
    if not all(map(math.isfinite, values)):
        raise ValueError(f"Nonfinite callback in {text}")
    return values


def examine(rows, snapshots, label, prefix):
    """Compare actual arguments and order, counting repeated differences once per change."""
    samples = []
    differences = []
    active = False
    for index, (row, elements) in enumerate(zip(rows, snapshots, strict=True)):
        action, = row["action"]
        if active and (row["label"] != label or action == "pointerDown"):
            raise ValueError(f"Unexpected press sequence at {index} for {label}")
        if row["label"] == label and action == "pointerDown":
            active = True
        native = history(elements, prefix)
        web = [r[2] for r in row["requests"] if r[0] == label]
        if samples:
            previous = samples[-1]
            for field, current in (("web", web), ("native", native)):
                assert current[:len(previous[field])] == previous[field], (index, label, field)
        phase = "holding" if active else "idle"
        if active and action in ("pointerUp", "pointerMove"):
            phase = "release" if action == "pointerUp" else "leave"
            active = False
        sample = dict(index=index, action=row["action"], target=row["label"], phase=phase,
                      native=native, web=web)
        # Even a matching reference cannot justify repeating after release.
        changed = native != (samples[-1]["native"] if samples else [])
        web_changed = web != (samples[-1]["web"] if samples else [])
        if (changed and phase != "holding") or (native != web and (changed or web_changed)):
            differences.append(index)
        samples.append(sample)
    if active or not samples:
        raise ValueError(f"Incomplete press sequence for {label}")
    return dict(samples=samples, differences=differences)


def run(args):
    argv = [args.cli, args.renderer, str(args.timers)]
    if args.recheck:
        argv += ["--recheck", str(args.recheck)]
    matrix = VisualMatrix("spins", argv, prefix="spin-calls")
    full, limits = {}, {}
    sources = []
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key, rows, actions = spin_hold.plan(theme, scale, args.timers, args.pointer)
            expanded, offsets = instrument(rows, actions)
            matrix.add(key, theme, scale, expanded)
            full[key] = rows, actions, expanded, offsets
            sources.extend(folder / (key + ".json") for folder in (args.timers, args.pointer))
    for folder, leave, times in ((args.limit, False, (150, 600)), (args.leave, True, (150, 600, 1200))):
        for ms in times:
            key = ("leave-" if leave else "release-") + str(ms)
            actions, expected = spin_limit.scenario(folder, ms, leave)
            # The original snapshots follow a clock advance. Read synchronously
            # after each boundary too, so a release is distinct from the next tick.
            edges = ["pointerMove", "pointerUp"] if leave else ["pointerUp", "pointerMove"]
            extra, expanded = [], []
            have_baseline = False
            for action in actions:
                expanded.append(action)
                if "tree" in action:
                    have_baseline = True
                elif have_baseline and next(iter(action)) in edges:
                    assert expanded[-2] == {"tree": True}
                    extra.append(len(expanded))
                    expanded.append({"tree": True})
            assert [next(iter(expanded[i-1])) for i in extra] == edges
            matrix.add(key, "light", 1, expanded)
            limits[key] = leave, expected, extra, expanded
            sources.append(folder / f"{ms}.json")
    hashes = {str(p.resolve()): digest(p) for p in sources}
    results = matrix.run()
    if len({result["executable"] for result in results.values()}) != 1:
        raise ValueError("Expected one executable for all nine scenarios")
    hold = dict(execution="rust-view", cases={}, issues=[])
    bounds = dict(cases={}, issues=[])
    report = dict(hold=hold, limits=bounds, boundaries={}, calls={}, references=hashes, differences=[])
    for key, (rows, actions, expanded, offsets) in full.items():
        result = results[key]
        steps = result["steps"]
        assert all(s["ok"] and s["action"] in a for s, a in zip(steps, expanded, strict=True))
        reads = set(offsets)
        original = dict(result, steps=[s for i, s in enumerate(steps) if i not in reads])
        spin_hold.compare(key, rows, actions, original, hold)
        snapshots = [steps[i]["elements"] for i in offsets]
        calls = report["calls"][key] = {}
        for name, prefix in (("Limit", "Limit "), ("Rejected", "Trace ")):
            item = calls[name] = examine(rows, snapshots, name, prefix)
            if item["differences"]:
                report["differences"].append([key, name, item["differences"]])
    for key, (leave, expected, extra, expanded) in limits.items():
        result = results[key]
        assert result["execution"] == "rust-view"
        steps = result["steps"]
        assert all(s["ok"] and s["action"] in a for s, a in zip(steps, expanded, strict=True))
        original = dict(result, steps=[s for i, s in enumerate(steps) if i not in extra])
        spin_limit.score(key, original, leave, expected, bounds)
        samples = report["boundaries"][key] = {}
        for i in extra:
            assert steps[i+1]["action"] == "advanceMs" and steps[i+2]["action"] == "tree"
            edge = steps[i-1]["action"]
            before = history(steps[i-2]["elements"], "Limit ")
            immediate = history(steps[i]["elements"], "Limit ")
            after = history(steps[i+2]["elements"], "Limit ")
            samples[edge] = dict(before=before, immediate=immediate, after=after)
            if immediate != before or after != immediate:
                report["differences"].append([key, edge, "continued"])
    assert hashes == {str(p.resolve()): digest(p) for p in sources}
    if args.recheck and json.loads((matrix.root / "calls.json").read_bytes()) != report:
        raise ValueError("Recorded callback comparison changed")
    (matrix.out / "calls.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print("Callback differences", report["differences"], "hold", len(hold["issues"]),
          "bounds", len(bounds["issues"]))
    return int(bool(report["differences"] or hold["issues"] or bounds["issues"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli")
    parser.add_argument("renderer")
    for name in ("timers", "pointer", "limit", "leave"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--recheck", type=Path)
    try:
        sys.exit(run(parser.parse_args()))
    except (AssertionError, ValueError, KeyError, IndexError, TypeError, RuntimeError, OSError) as exc:
        print("Incomplete spin callback evidence", repr(exc), file=sys.stderr)
        sys.exit(2)
