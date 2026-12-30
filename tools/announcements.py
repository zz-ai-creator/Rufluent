"""Compare application announcements with pinned React ariaNotify and DOM traces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, directory = sys.argv[1:]
ref = Path(directory)
out = Path(tempfile.mkdtemp(prefix="announcements-", dir="target/rust"))
print(out, flush=True)
source = Path("examples/providers")


def expected(name):
    baseline = json.loads((ref / (name + ".json")).read_bytes())
    assert baseline["version"] == "9.75.0"
    states = baseline["states"]
    assert states[-1]["intercept"] == [["Private", {}]]
    return states


def run(entry):
    scenario = source / (entry + ".json")
    path = out / (entry + ".json")
    with path.open("wb") as log:
        subprocess.run([cli, "test", "-p", "rufluent-providers", str(source / "src" / (entry + ".rv")),
                        "--scenario", str(scenario), "--engine", "native", "--ruvis-path", renderer,
                        "--json"], stdout=log, check=True)
    steps = json.loads(path.read_bytes())["steps"]
    assert len(steps) == len(json.loads(scenario.read_bytes()))
    return [step["announcement"] for step in steps if "announcement" in step]


def notice(sequence, text, high):
    return dict(sequence=sequence, text=text, assertive=high)


dom = expected("dom")
regions = [s["regions"][0] for s in dom if s["regions"]]
assert [priority for priority, _ in regions] == ["assertive"] * 8
a, b = regions[1][1], regions[5][1]
assert a and b and [text for _, text in regions] == ["", a, a, a, a, b, b, ""]
# Idle clears the DOM region. Scene retains its last submission until another one.
batch = [None] + [notice(1, a, True)] * 5 + [notice(2, b, True)] * 3
# A new batch after idle sends immediately. Unmount before the next deadline
# must discard pending messages. Remount allocates a fresh announcer.
batch.extend([notice(3, a, True), notice(3, a, True), notice(4, b, True)])
calls = expected("notify")[-1]["calls"]
assert len(calls) == 10
single = [notice(i, text, opts["priority"] == "high") for i, (text, opts) in enumerate(calls, 1)]
# Same-frame bursts expose only their final submission and the sequence delta.
direct = [None, *single, single[-1], dict(single[6], sequence=17), dict(single[-1], sequence=20)]
issues = []
for name, wanted in (("Announce", batch), ("Direct", direct)):
    actual = run(name)
    if actual != wanted:
        issues.append(dict(entry=name, expected=wanted, actual=actual))
(out / "report.json").write_text(json.dumps(dict(issues=issues), indent=2))
print("announcement snapshots", len(batch) + len(direct), "failed scenarios", len(issues))
sys.exit(int(bool(issues)))
