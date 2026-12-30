"""Check input.value assignment during IME against the independent DOM capture."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")

cli, renderer, source = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(prefix="ime-write-native-", dir="target/rust")).resolve()
print(root, flush=True)
modes = {"accept": None, "echo": "Echo", "reject": "Reject", "preeditOnly": "Preedit only",
         "replaceOnce": "Replace first"}
labels = {"input": "Name", "textarea": "Memo"}
reference = json.loads((source / "report.json").read_bytes())
jobs = []
for kind, label in labels.items():
    for mode, button in modes.items():
        steps = [{"click": button}] if button else []
        steps.extend([{"focus": label}, {"key": "Control+a"}])
        for action in [{"ime": {"preedit": "n"}}, {"ime": {"preedit": "ni"}},
                       {"ime": {"commit": "\u4f60"}}, {"key": "Tab"}]:
            steps.extend([action, {"advanceMs": 32}, {"tree": True}])
        name = kind + "-" + mode
        path = root / (name + ".json")
        path.write_text(json.dumps(steps))
        for theme in ("light", "dark"):
            for scale in (1, 2):
                key = f"{theme}-{scale}-{name}"
                assert json.loads((source / (key + ".json")).read_bytes()) == reference["cases"][name]
                jobs.append(dict(id=key, theme=theme, scale=scale, scenario=str(path)))
matrix = root / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-events", "examples/events/src/ValueWrite.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                      capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert not proc.returncode and data["ok"], str(data.get("diagnostics") or data.get("cases"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for job, case in zip(jobs, data["cases"], strict=True):
    key = job["id"]
    _, _, kind, mode = key.split("-")
    output = case["result"]
    assert case["id"] == key and output["ok"] and output["behavior"] == "rust" and not output["requiresVm"]
    assert len(output["steps"]) == 14 + bool(modes[mode]) and all(s["ok"] for s in output["steps"])
    trees = [s["elements"] for s in output["steps"] if s["action"] == "tree"]
    expected_events = []
    rows = report["cases"][key] = []
    initial_ids = None
    for i, (tree, expected) in enumerate(zip(trees, reference["cases"][kind + "-" + mode], strict=True)):
        def read(prefix):
            line, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
            assert line.endswith(".")
            return line[len(prefix):-1]

        nodes = [n for n in tree if n.get("selection") and n.get("label") in labels.values()]
        editors = {n["label"]: n for n in nodes}
        ids = {label_name: node["id"] for label_name, node in editors.items()}
        assert len(nodes) == len(labels) and set(ids) == set(labels.values())
        assert len(set(ids.values())) == len(labels)
        if initial_ids is None:
            initial_ids = ids
        assert ids == initial_ids
        editor = editors[labels[kind]]
        for label, node in editors.items():
            composing = label == labels[kind] and i < 2 and (
                mode in ("accept", "echo") or mode == "replaceOnce" and i == 1
            )
            if node["selection"]["composing"] is not composing:
                report["issues"].append([key, i, label, "composing", node["selection"]["composing"], composing])
        expected_events.extend(expected["events"])
        events = []
        for item in read("Events ").split("|"):
            if item:
                event, composing, input_type, text, value, a, b = item.split(":")
                events.append([event, {"~": None, "true": True, "false": False}[composing],
                               None if input_type == "~" else input_type, None if text == "~" else text,
                               value, int(a), int(b)])
        actual = dict(events=events, focused=editor["focused"], display=editor["selection"]["display"],
                      selection=read("Range "), model=read("Model "), requests=read("Requests "))
        rows.append(actual)
        display, start, end = expected["selection"]
        model = "Q\U0001f600" if mode == "replaceOnce" else "Base"
        if i >= 2:
            model = display
        requests = "" if i < 2 else next(e[4] for e in reversed(expected_events) if e[0] == "input") + "|"
        targets = dict(events=expected_events, focused=expected["focused"], display=display,
                       selection=f"{start}:{end}", model=model, requests=requests)
        for other, node in editors.items():
            if other != labels[kind] and node["selection"]["display"] != model:
                report["issues"].append([key, i, other, node["selection"]["display"], model])
        for field in targets:
            if actual[field] != targets[field]:
                report["issues"].append([key, i, field, actual[field], targets[field]])
(root / "report.json").write_text(json.dumps(report, indent=2))
print(len(jobs), "cases", len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
