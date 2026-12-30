"""Compare input delivery to the form and check committed Rust models."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Enable assertions")
cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(dir="target/rust", prefix="ime-feedback-")).resolve()
print(root, flush=True)
jobs, records = [], {}
labels = ("Name", "Rejected", "Memo")
for label in labels:
    steps = [{"focus": label}, {"key": "Control+a"}, {"tree": True}]
    for command in [{"ime": {"preedit": "n"}}, {"ime": {"preedit": "ni"}},
                    {"ime": {"commit": "\u4f60"}}, {"key": "Tab"}]:
        steps.extend([command, {"tree": True}])
    (root / (label+".json")).write_text(json.dumps(steps))
for theme in ("light", "dark"):
    for scale in (1, 2):
        profile = f"{theme}-{scale}"
        source = json.loads((reference / (profile+".json")).read_bytes())
        assert source["version"] == "9.75.0" and len(source["rows"]) == 3
        for label in labels:
            key = profile+"-"+label
            records[key] = source["rows"][label.lower()]
            jobs.append(dict(id=key, theme=theme, scale=scale, scenario=str(root / (label+".json"))))
matrix = root / "matrix.json"
matrix.write_text(json.dumps(jobs))
proc = subprocess.run([cli, "test", "-p", "rufluent-events", "examples/events/src/Feedback.rv",
                       "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                      capture_output=True)
(root / "trace.json").write_bytes(proc.stdout)
data = json.loads(proc.stdout)
assert proc.returncode == 0 and data["ok"], str(data.get("cases"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for job, case in zip(jobs, data["cases"], strict=True):
    name = job["id"]
    label = name.split("-")[-1]
    result = case["result"]
    assert case["id"] == name and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
    assert len(result["steps"]) == 11 and all(s["ok"] for s in result["steps"])
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    assert len(trees) == 5
    actual = report["cases"][name] = []
    initial_ids = None
    for i, (tree, expected) in enumerate(zip(trees, records[name], strict=True)):
        def read(prefix):
            line, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
            assert line.endswith(".")
            return line[len(prefix):-1]

        nodes = [n for n in tree if n.get("selection") and n.get("label") in labels]
        editors = {n["label"]: n for n in nodes}
        ids = {label_name: node["id"] for label_name, node in editors.items()}
        assert len(nodes) == len(labels) and set(ids) == set(labels)
        assert len(set(ids.values())) == len(labels)
        if initial_ids is None:
            initial_ids = ids
        assert ids == initial_ids
        editor = editors[label]
        events = []
        for item in read("Events ").split("|"):
            if item:
                kind, value, composing = item.split(":")
                events.append([kind, value, {"true": True, "false": False, "~": None}[composing]])
        row = dict(focus=editor["focused"], display=editor["selection"]["display"], events=events,
                   models=read("Models "), requests=read("Requests "))
        actual.append(row)
        for field in ("focus", "display", "events"):
            if row[field] != expected[field]:
                report["issues"].append([name, i, field, row[field], expected[field]])
        # The Vue request should correspond to the final native input.
        # A refused request must not be retried when the editor loses focus.
        requests = ""
        if label == "Rejected" and i >= 3:
            inputs = [value for kind, value, _ in events if kind == "input"]
            assert inputs
            requests = inputs[-1] + "|"
        if row["requests"] != requests:
            report["issues"].append([name, i, "requests", row["requests"], requests])
        # Vue updates on commit. The controlled field refuses its request.
        models = ["", "Base", ""]
        if i >= 3 and label != "Rejected":
            models[labels.index(label)] = "\u4f60"
        for other, target in zip(labels, models, strict=True):
            observed = editors[other]["selection"]["display"]
            if other != label and observed != target:
                report["issues"].append([name, i, other, observed, target])
        if row["models"] != "|".join(models):
            report["issues"].append([name, i, "models", row["models"], "|".join(models)])
(root / "report.json").write_text(json.dumps(report, indent=2))
print(len(jobs), "cases,", len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
