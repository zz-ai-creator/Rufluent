"""Compare application announcements with pinned React ariaNotify and DOM traces."""
import json
from pathlib import Path
import sys
import tempfile
from visual_matrix import VisualMatrix

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, directory, *options = sys.argv[1:]
ref = Path(directory)
out = Path(tempfile.mkdtemp(prefix="announcements-", dir="target/rust"))
print(out, flush=True)
source = Path("examples/providers")
captures = {}
if options:
    if len(options) != 2 or options[0] != "--recheck":
        raise ValueError("Expected --recheck <capture>")
    captures = json.loads((Path(options[1]) / "report.json").read_bytes())["captures"]


def expected(name):
    baseline = json.loads((ref / (name + ".json")).read_bytes())
    assert baseline["version"] == "9.75.0"
    states = baseline["states"]
    assert states[-1]["intercept"] == [["Private", {}]]
    return states


def run(entry):
    scenario = source / (entry + ".json")
    args = [cli, renderer, directory]
    if options:
        args.extend(["--recheck", captures[entry]])
    matrix = VisualMatrix("providers", argv=args, prefix="announcement")
    actions = json.loads(scenario.read_bytes())
    matrix.add(entry, "light", 1, actions)
    matrix.files.extend([source / "src/Sender.rv", ref / "dom.json", ref / "notify.json"])
    result = matrix.run(source=str(source / "src" / (entry + ".rv")))[entry]
    assert result["behavior"] == "rust" and not result["requiresVm"]
    steps = result["steps"]
    assert len(steps) == len(actions) and all(step["ok"] for step in steps)
    assert ["announcement" in step for step in steps] == ["announcement" in action for action in actions]
    captures[entry] = str(matrix.root)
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
(out / "report.json").write_text(json.dumps(dict(captures=captures, issues=issues), indent=2))
print("announcement snapshots", len(batch) + len(direct), "failed scenarios", len(issues))
sys.exit(int(bool(issues)))
