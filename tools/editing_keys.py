"""Compare wrapper and form keyboard delivery while composing in two editors."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="editing-keys-")).resolve()
print(root, flush=True)
actions = []
for label in ("Name", "Memo"):
    actions.extend([{"focus": label}, {"key": "ArrowLeft"}, {"ime": {"preedit": "ni"}},
                    {"tree": True}, {"key": "ArrowRight"}, {"tree": True}, {"ime": {"commit": "\u4f60"}}, {"key": "ArrowLeft"},
                    {"assertFocused": label}, {"tree": True}])
scenario = root / "scenario.json"
scenario.write_text(json.dumps(actions))
jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
        for theme in ("light", "dark") for scale in (1, 2)]
matrix = root / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-events", "examples/events/src/EditingKeys.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                      capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for job, case in zip(jobs, data["cases"], strict=True):
    key = job["id"]
    source = json.loads((reference / f"{key}.json").read_bytes())
    assert source["version"] == "9.75.0" and [r["id"] for r in source["rows"]] == ["name", "memo"]
    result = case["result"]
    assert case["id"] == key and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == 20 and all(s["ok"] for s in result["steps"])
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    assert len(trees) == 6
    observed = report["cases"][key] = []
    prior = ""
    models = ["", ""]
    for i, (ref, tree) in enumerate(zip(source["rows"], trees[2::3], strict=True)):
        active, = [n for n in tree if n.get("focused")]
        selection = active["selection"]
        text, = [n["text"] for n in tree if (n.get("text") or "").startswith("Keys ")]
        model, = [n["text"] for n in tree if (n.get("text") or "").startswith("Model ")]
        trace = text[5:-1]
        assert text.endswith(".") and trace.startswith(prior)
        events = []
        for entry in trace[len(prior):].split("|"):
            if entry:
                phase, kind, arrow, target, flags = entry.split(":")
                assert len(flags) == 5 and set(flags) <= {"1", "0"}
                events.append([phase, kind, arrow, target, *(c == "1" for c in flags)])
        assert len(ref["preedit"]) == 2
        snapshots = []
        for stage, (web, interim) in enumerate(zip(ref["preedit"], trees[i*3:i*3+2], strict=True)):
            editor, = [n for n in interim if n.get("focused")]
            interim_text, = [n["text"] for n in interim if (n.get("text") or "").startswith("Keys ")]
            assert interim_text[5:-1].startswith(prior)
            segment = interim_text[5+len(prior):-1]
            assert trace.startswith(prior + segment)
            state = dict(active=editor["label"].lower(), display=editor["selection"]["display"],
                         composing=editor["selection"]["composing"], delivered=segment.count("|"))
            # The native editor holds preedit outside the committed value.
            pending_model, = [n["text"] for n in interim if (n.get("text") or "").startswith("Model ")]
            pending = [editor["value"], pending_model]
            before_commit = ["", "Model " + "|".join(models) + "."]
            if pending != before_commit:
                report["issues"].append([key, ref["id"], "early commit", stage, pending, before_commit])
            snapshots.append(state)
            baseline = dict(active=web["active"], display=web["display"], composing=True, delivered=web["delivered"])
            if state != baseline:
                report["issues"].append([key, ref["id"], "preedit", stage, state, baseline])
        prior = trace
        models[i] = ref["value"]
        expected = dict(active=ref["active"], events=ref["events"], value=ref["value"],
                        display=ref["value"], selected="",
                        caret=ref["selection"][1], composing=False, model="Model " + "|".join(models) + ".")
        assert ref["selection"] == [0, 0] and len(ref["events"]) == 12
        actual = dict(active=active["label"].lower(), value=active["value"], events=events,
                      display=selection["display"], selected=selection["text"],
                      caret=selection["caret"], composing=selection["composing"], model=model)
        observed.append(dict(actual, preedit=snapshots))
        for field, value in expected.items():
            if actual[field] != value:
                report["issues"].append([key, ref["id"], field, actual[field], value])
    print(key, len(report["issues"]))
(root / "report.json").write_text(json.dumps(report, indent=2))
sys.exit(int(bool(report["issues"])))
