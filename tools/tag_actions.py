"""Compare independent primary and secondary disabled states with Fluent."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="tag-actions-native-")).resolve()
print(out, flush=True)
keys = "Tab Tab ArrowRight ArrowRight Delete Enter End Backspace End Space Tab Shift+Tab Home Delete".split()
steps = [step for key in keys for step in ({"key": key}, {"tree": True})]
scenario = out / "steps.json"
scenario.write_text(json.dumps(steps))
jobs = []
expected = {}
report = dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), references={}, cases={}, issues=[])
for theme in ("light", "dark"):
    for scale in (1, 2):
        name = f"{theme}-{scale}"
        data = (reference / f"{name}.json").read_bytes()
        report["references"][name] = hashlib.sha256(data).hexdigest()
        ref = json.loads(data)
        assert ref["version"] == "9.75.0"
        assert [row["key"] for row in ref["rows"]] == keys
        expected[name] = ref["rows"]
        jobs.append(dict(id=name, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))

matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-tags", "examples/tags/src/Actions.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                      capture_output=True)
(out / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert not proc.returncode and data["ok"]
for job, case in zip(jobs, data["cases"], strict=True):
    name = job["id"]
    run = case["result"]
    assert case["id"] == name and not case["exitCode"] and run["ok"]
    assert run["behavior"] == "rust" and not run["requiresVm"]
    assert len(run["steps"]) == len(steps) and all(step["ok"] for step in run["steps"])
    rows = report["cases"][name] = []
    for index, (ref, step) in enumerate(zip(expected[name], run["steps"][1::2], strict=True)):
        nodes = step["elements"]
        history, = [n["label"] for n in nodes if (n["label"] or "").startswith("History ")]
        buttons = [[n["label"], n["disabled"], n["focused"], n["ariaPressed"]]
                   for n in nodes if n["role"] == "Button"]
        wanted = [[label, disabled, focus, {"true": True, "false": False, None: None}[pressed]]
                  for label, disabled, focus, pressed in ref["buttons"]]
        assert len(set(b[0] for b in wanted)) == len(wanted) == 7
        rows.append(dict(history=history, buttons=buttons))
        for field, actual, target in (("history", history, ref["history"]),
                                      ("buttons", sorted(buttons), sorted(wanted))):
            if actual != target:
                report["issues"].append([name, index, field, actual, target])
(out / "report.json").write_text(json.dumps(report, indent=2))
print(len(jobs), "profiles,", len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
