"""Compare committed out-of-range spins and subsequent pointer steps."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")

cli, renderer, reference = map(Path, sys.argv[1:])
root = Path(tempfile.mkdtemp(prefix="spin-bounds-", dir="target/rust")).resolve()
print(root, flush=True)
actions = ["start", "9", "Enter", "up", "-4", "Enter", "down", "9", "Enter", "down",
           "-4", "Enter", "up", "5", "Enter", "down", "0", "Enter", "up"]
matrix = []
references = {}
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        ref = json.loads((reference / f"{key}.json").read_bytes())
        assert ref["version"] == "9.75.0"
        assert [s["action"] for s in ref["states"]] == actions
        references[key] = ref["states"]
        points = ref["points"]
        steps = []
        for action in actions:
            if action in ("up", "down"):
                at = points["Quantity " + action]
                steps.extend([{"pointerMove": at}, {"pointerDown": at}, {"advanceMs": 50},
                              {"pointerMove": [6, 6]}, {"pointerUp": [6, 6]}])
            elif action == "Enter":
                steps.append({"key": action})
            elif action != "start":
                at = points["Quantity"]
                steps.extend([{"pointerMove": at}, {"pointerDown": at}, {"pointerUp": at},
                              {"key": "Control+a"}, {"type": action}])
            steps.extend([{"advanceMs": 85}, {"tree": True}])
        scenario = root / f"{key}.json"
        scenario.write_text(json.dumps(steps, indent=2))
        matrix.append(dict(id=key, theme=theme, scale=scale, scenario=str(scenario)))

file = root / "matrix.json"
file.write_text(json.dumps(matrix))
result = subprocess.run([cli, "test", "-p", "rufluent-spins", "--engine", "native", "--ruvis-path",
                         renderer, "--matrix", file, "--json"], capture_output=True)
(root / "trace.json").write_bytes(result.stdout)
data = json.loads(result.stdout)
assert not result.returncode and data["ok"], str(data.get("diagnostics"))[:500]
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
for key, case in zip(references, data["cases"], strict=True):
    output = case["result"]
    assert key == case["id"] and output["ok"] and not output["requiresVm"] and output["behavior"] == "rust"
    assert len(output["steps"]) == 104 and all(step["ok"] for step in output["steps"])
    trees = [s["elements"] for s in output["steps"] if s["action"] == "tree"]
    rows = report["cases"][key] = []
    for i, (tree, target) in enumerate(zip(trees, references[key], strict=True)):
        def find(role, label):
            node, = [item for item in tree if item["role"] == role and item["label"] == label]
            return node

        spin = find("SpinButton", "Quantity")
        disabled = [find("Button", label + direction)["disabled"]
                    for label in ("Quantity", "Disabled", "Read only") for direction in (" up", " down")]
        row = dict(action=actions[i], value=spin["selection"]["display"], focused=spin["focused"],
                   raw=spin["ariaValueNow"], ax=spin["accessibleValueNow"],
                   axText=spin["accessibleValueText"], disabled=disabled)
        rows.append(row)
        assert row.keys() == target.keys()
        for field in row:
            if row[field] != target[field]:
                report["issues"].append([key, i, field, row[field], target[field]])
(root / "report.json").write_text(json.dumps(report, indent=2))
print(len(matrix), "profiles", len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
