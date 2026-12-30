"""Verify Gallery playback resets after leaving a non-final session."""
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main(cli, renderer):
    if not __debug__:
        raise RuntimeError("Assertions required")
    out = Path(tempfile.mkdtemp(dir="target/rust", prefix="gallery-schedule-")).resolve()
    print(out, flush=True)
    # The pending tick from the second card would select the third, never the first.
    home = [{"assertVisible": "09:00 Walk through the latest draft"},
            {"inspect": "Play sessions"}, {"inspect": "Show walkthrough"}]
    steps = [{"click": label} for label in ("Tabs", "Lists and options", "Color choices",
                                            "Choose reviewers", "Review schedule")]
    steps += [
        {"click": "Next session"}, {"assertVisible": "13:00 Review the accessibility findings"},
        {"focus": "Play sessions"}, {"key": "Space"}, {"inspect": "Play sessions"},
        {"inspect": "Show accessibility"}, {"advanceMs": 1000},
        {"click": "Review notes"}, {"click": "Back to schedule"}, *home,
        {"advanceMs": 4100}, *home,
        {"focus": "Play sessions"}, {"key": "Space"}, {"advanceMs": 3999},
        {"assertVisible": "09:00 Walk through the latest draft"}, {"advanceMs": 1},
        {"assertVisible": "13:00 Review the accessibility findings"}, {"inspect": "Play sessions"},
        {"inspect": "Show accessibility"},
    ]
    scenario = out / "scenario.json"
    scenario.write_text(json.dumps(steps, indent=2))
    jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
            for theme, scale in itertools.product(("light", "dark"), (1, 2))]
    matrix = out / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    proc = subprocess.run([cli, "test", "-p", "rufluent-gallery", "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
    (out / "trace.json").write_bytes(proc.stdout)
    (out / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert not proc.returncode and data["ok"], str(data.get("diagnostics"))[:500]
    results = {}
    for job, case in zip(jobs, data["cases"], strict=True):
        key = job["id"]
        r = case["result"]
        assert case["id"] == key and not case["exitCode"] and r["ok"], key
        assert r["behavior"] == "rust" and not r["requiresVm"]
        assert len(r["steps"]) == len(steps) and all(s["ok"] for s in r["steps"])
        rows = [s["semantics"] for s in r["steps"] if s["action"] == "inspect"]
        buttons, pages = rows[::2], rows[1::2]
        assert len(buttons) == len(pages) == 4
        assert all(b["role"] == "Button" and b["name"] == "Play sessions" for b in buttons)
        ids = [b["elementId"] for b in buttons]
        assert all(ids) and ids[0] != ids[1] and len(set(ids[1:])) == 1, ids
        assert [b["ariaPressed"] for b in buttons] == [True, False, False, True], buttons
        assert [b["focused"] for b in buttons] == [True, False, False, True], buttons
        assert all(p["role"] == "Tab" and p["selected"] is True for p in pages), pages
        assert [p["name"] for p in pages] == [
            "Show accessibility", "Show walkthrough", "Show walkthrough", "Show accessibility"]
        results[key] = dict(steps=len(steps), ids=ids)
        print(key, len(steps), ids)
    report = dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), cases=results)
    (out / "report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
