"""Compare tag removal requests, bubbling keys, clicks and focus transitions with Chrome."""
import hashlib
import json
import ruvis_pin
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")
if sys.argv[4:] not in ([], ["--split"]):
    raise SystemExit("Optional flag: --split")
split = "--split" in sys.argv
cli, renderer, reference = map(Path, sys.argv[1:4])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="tag-dismiss-native-")).resolve()
print(out, flush=True)
source = reference / "records.json"
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
env = ruvis_pin.environment(renderer)
report = dict(revision=ruvis_pin.REV, split=split, cli=digest(cli), reference=digest(source), cases={}, issues=[])
web = json.loads(source.read_bytes())
assert web["version"] == "9.75.0"
records = web["records"]
assert [(r["locked"], r["n"], r["i"], r["key"]) for r in records] == [
    (locked, n, i, key) for locked in (False, True) for n in (1, 3)
    for i in reversed(range(n)) for key in ("Delete", "Backspace", "Enter", "Space")
]
jobs = []
for index, record in enumerate(records):
    steps = [{"click": "One person" if record["n"] == 1 else "Three people"}]
    if record["locked"]:
        steps.append({"click": "Keep selected"})
    steps.append({"focus": "People"})
    steps.extend([{"key": "ArrowLeft"}] * (record["n"] - record["i"]))
    steps.extend([{"assertFocused": {"label": record["before"], "role": "Option"}},
                  {"tree": True}])
    if split:
        steps.extend([{"keyDown": record["key"]}, {"keyUp": record["key"]}])
    else:
        steps.append({"key": record["key"]})
    steps.append({"tree": True})
    path = out / f"{index}.json"
    path.write_text(json.dumps(steps))
    jobs.append(dict(id=str(index), scale=1, theme="light", motion="reduce", scenario=str(path)))

matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
result = subprocess.run([cli, "test", "-p", "rufluent-tag-picker", "examples/tag-picker/src/Dismiss.rv",
                         "--engine", "native", *ruvis_pin.renderer_args(renderer), "--matrix", matrix, "--json"],
                        capture_output=True, env=env)
(out / "matrix.trace.json").write_bytes(result.stdout)
data = json.loads(result.stdout)
assert not result.returncode and data["ok"] and digest(source) == report["reference"]
ruvis_pin.record_hosts(data, renderer, env, out / "ruvis-pin.json", out / "matrix.trace.json")
for job, case, record in zip(jobs, data["cases"], records, strict=True):
    run = case["result"]
    assert case["id"] == job["id"] and case["exitCode"] == 0
    assert run["ok"] and run["behavior"] == "rust" and not run["requiresVm"]
    assert len(run["steps"]) == len(json.loads(Path(job["scenario"]).read_bytes()))
    assert all(step["ok"] for step in run["steps"])
    before = run["steps"][-4 if split else -3]["elements"]
    nodes = run["steps"][-1]["elements"]
    selected = [n for n in nodes if n["role"] == "Option"]
    selected.sort(key=lambda n: n["layoutBounds"]["x"])
    focused, = [n["label"] for n in nodes if n["focused"]]
    labels = [n["label"] or "" for n in nodes]
    history, = [v for v in labels if v.startswith("History ")]
    bubble, = [v for v in labels if v.startswith("Bubble ")]
    # Arrow navigation also moves focus. Compare only the last key, as in Chrome.
    prior, = [n["label"] for n in before
              if (n["label"] or "").startswith("Bubble ")]
    assert prior.endswith(".") and bubble.startswith(prior[:-1]) and bubble.endswith(".")
    timeline = bubble[len(prior) - 1:-1]
    prior_targets, = [n["label"] for n in before
                      if (n["label"] or "").startswith("Targets ")]
    targets, = [v for v in labels if v.startswith("Targets ")]
    assert len(timeline) == targets.count("|") - prior_targets.count("|")
    assert targets.startswith(prior_targets[:-1]) and targets.endswith(".")
    identities = {n["elementId"]: n["label"] for n in before
                  if n["role"] in ("Option", "EditableComboBox")}
    assert all(identities)
    assert sorted(identities.values()) == sorted(["People"] + ["Ada", "Ben", "Drew"][:record["n"]])
    ids = targets[len(prior_targets)-1:-1].split("|")[:-1]
    names = [identities.get(i) for i in ids]
    codes = {"keydown": ("D", "X"), "keyup": ("U", "Y"), "click": ("C", "C")}
    codes.update({"focusout": ("O", "O"), "focusin": ("I", "I")})
    sequence = "".join(codes[kind][cancelled] for kind, _, cancelled in record["events"])
    # Preserve duplicates, but classify wrong order separately from wrong target.
    def routed(trace, labels):
        by_kind = {}
        for code, label in zip(trace, labels, strict=True):
            kind = {"X": "D", "Y": "U"}.get(code, code)
            by_kind.setdefault(kind, []).append(label)
        return by_kind

    def keys(trace):
        return "Bubble " + trace.replace("O", "").replace("I", "") + "."

    expected = dict(focus=record["focus"], selected=record["selected"],
                    history=record["history"], bubble=keys(sequence), timeline=sequence,
                    targets=routed(sequence, [e[1] for e in record["events"]]))
    actual = dict(focus=focused, selected=[n["label"] for n in selected],
                  history=history, bubble=keys(timeline), timeline=timeline, targets=routed(timeline, names))
    report["cases"][job["id"]] = actual
    for field, value in actual.items():
        if value != expected[field]:
            report["issues"].append([job["id"], field, value, expected[field]])
(out / "report.json").write_text(json.dumps(report, indent=2))
print(len(jobs), "cases,", len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
