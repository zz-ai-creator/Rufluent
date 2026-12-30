"""Correlate React's onChange nativeEvent with physical presses in a spin_calls run."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import spin_limit

PROFILES = ("light-1", "light-2", "dark-1", "dark-2")
BOUNDS = ("release-150", "release-600", "leave-150", "leave-600", "leave-1200")


def trace(record):
    """Return the Limit histories without and with callbacks from a released press."""
    events = record["events"]
    rows = record["checkpoints"]
    offset = 0
    press = origin = release = None
    requests, held, late, histories = [], [], [], []
    previous = 0
    for step, row in enumerate(rows):
        action, = row["action"]
        end = row["offset"]
        assert offset <= end <= len(events)
        kinds = [e["type"] for e in events[offset:end]]
        assert kinds.count("pointerdown") == int(action == "pointerDown")
        assert kinds.count("pointerup") == int(action == "pointerUp")
        for i in range(offset, end):
            e = events[i]
            assert e["trusted"] is True and previous <= e["ms"]
            previous = e["ms"]
            kind = e["type"]
            if kind == "pointerdown":
                assert press is None and e["button"].rsplit(" ", 1)[0] == row["label"]
                press, origin, release = e, None, None
            elif kind == "mousedown":
                assert press and origin is None and not release
                assert e["button"] == press["button"] and press["disabled"] is e["disabled"] is False
                origin = i
            elif kind == "pointerup":
                assert press and press["pointerId"] == e["pointerId"]
                assert e["button"] is None or e["button"] == press["button"]
                assert kinds.count("mouseup") == int(not e["disabled"])
                release, press = e, None
            elif kind == "mouseup":
                assert release and release["button"] == e["button"]
                origin = None
            elif kind == "mouseleave":
                if origin is not None and events[origin]["button"] == e["button"]:
                    origin = None
            else:
                assert kind == "request" and origin is not None and e["origin"] == origin
                down = events[origin]
                assert e["name"] == down["button"].rsplit(" ", 1)[0]
                requests.append([e["name"], "mousedown", e["value"]])
                if release:
                    assert release["disabled"] is True and release["tag"] == "svg"
                    assert release["button"] == down["button"] == "Limit up"
                    assert e["ms"] > release["ms"]
                    late.append(dict(step=step, origin=origin, value=e["value"],
                                     delayMs=round(e["ms"] - release["ms"], 3)))
                elif e["name"] == "Limit":
                    held.append(e["value"])
        assert requests == [r[:3] for r in row["requests"]]
        histories.append((held.copy(), [v for name, _, v in requests if name == "Limit"]))
        offset = end
    assert offset == len(events) and press is None
    return histories, late


def load(directory, calls):
    manifest = json.loads((directory / "manifest.json").read_bytes())
    references = {(h, Path(f).stem): Path(f) for f, h in calls["references"].items()}
    jsx = Path(__file__).with_name("reference").joinpath("spins.jsx").read_bytes()
    assert hashlib.sha256(jsx).hexdigest() == manifest["jsx"]
    log = b"window.requests.push([name,e.type,data.value,data.displayValue])"
    assert jsx.count(log) == 1
    observed = jsx.replace(log, b"(window.observeSpin(name,e,data)," + log + b")")
    assert hashlib.sha256(observed).hexdigest() == manifest["observed"]
    expected = {clock + "-" + p for p in PROFILES for clock in ("timers", "pointer")} | set(BOUNDS)
    assert manifest["cases"].keys() == expected
    assert len(references) == len(expected)
    for key, meta in manifest["cases"].items():
        path = references.pop((meta["reference"], key.split("-", 1)[1]))
        files = [path.read_bytes(), (directory / (key + ".json")).read_bytes()]
        for body, field in zip(files, ("reference", "record"), strict=True):
            assert hashlib.sha256(body).hexdigest() == meta[field]
        original, record = map(json.loads, files)
        assert all(original[k] == manifest[k] for k in ("browser", "version"))
        rows = record["checkpoints"]
        if key in BOUNDS:
            mode, ms = key.split("-")
            steps, expected_lists = spin_limit.scenario(path.parent, int(ms), mode == "leave")
            assert path.name == ms + ".json"
            # The browser moves to each button inside pointerDown. The native
            # scenario records those two moves separately before pressing.
            assert all(steps[i]["pointerMove"] == steps[i+1]["pointerDown"] for i in (0, 5))
            actions = [a for i, a in enumerate(steps) if i not in (0, 5) and "tree" not in a]
            assert [r["action"] for r in rows] == actions
            assert all(r["label"] == "Limit" for r in rows)
            assert rows[-1]["requests"] == original["requests"]
            assert [[v[2] for v in rows[i]["requests"]] for i in (5, 7, 9)] == expected_lists
        else:
            assert key == ("pointer-" if original["pointerClock"] else "timers-") + path.stem
            assert [{k: v for k, v in r.items() if k != "offset"} for r in rows] == original["rows"]
        yield key, record


def compare(calls, records):
    """Never drop delayed requests from the strict comparison."""
    issues, routes, clocks = [], {}, {}
    for key, record in records:
        samples, late = trace(record)
        rows = record["checkpoints"]
        clocks[key] = dict(steps=len(rows), requests=len(rows[-1]["requests"]), late=late)
        if key in BOUNDS:
            native = calls["limits"]["cases"][key]
            for i in (6, 8):
                edge, = rows[i]["action"]
                assert calls["boundaries"][key][edge] == dict.fromkeys(("before", "immediate", "after"), native[0])
            for i, values in zip((5, 7, 9), native, strict=True):
                assert values == samples[i][0] == native[0]
                if values != samples[i][1]:
                    issues.append([key, "released" if i == 7 else "left", values, samples[i][1]])
            routes[key] = late
        elif key.startswith("pointer-"):
            profile = key.removeprefix("pointer-")
            native = calls["calls"][profile]["Limit"]["samples"]
            for row, checkpoint, pair in zip(rows, native, samples, strict=True):
                assert row["action"] == checkpoint["action"] and row["label"] == checkpoint["target"]
                assert (checkpoint["native"], checkpoint["web"]) == pair
            routes[profile] = late
    assert issues == calls["limits"]["issues"]
    changes, hold = [], []
    for p in PROFILES:
        assert [e["value"] for e in routes[p]] == [e["value"] for e in clocks["timers-" + p]["late"]]
        if routes[p]:
            changes.append([p, "Limit", sorted({e["step"] for e in routes[p]})])
            last = calls["calls"][p]["Limit"]["samples"][-1]
            hold.append([p, "Limit", "requests", last["native"], last["web"]])
    assert changes == calls["differences"]
    assert calls["hold"]["issues"] == hold
    return dict(observations=clocks, routes={k: len(v) for k, v in routes.items()},
                failures=len(issues) + len(changes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calls", type=Path)
    parser.add_argument("browser", type=Path)
    args = parser.parse_args()
    if not __debug__:
        sys.exit(2)
    try:
        data = json.loads((args.calls / "calls.json").read_bytes())
        result = compare(data, load(args.browser, data))
        print(json.dumps(result, sort_keys=True))
        sys.exit(int(bool(result["failures"])))
    except (AssertionError, KeyError, ValueError, TypeError, IndexError, OSError) as error:
        print("Incomplete SpinButton evidence", repr(error), file=sys.stderr)
        sys.exit(2)
