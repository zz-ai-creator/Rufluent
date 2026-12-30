"""Compare both SplitNavItem secondary slots and defaultChecked on remount."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import ruvis_pin

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="nav-split-life-")).resolve()
print(out, flush=True)
slot, flip, after = "click Toggle slot", "click Flip default", "click After"
actions = [
    "start", "Tab", "Tab", "Tab", "Tab", "Enter", "Tab", "Space", "Tab", "Shift+Tab", "Shift+Tab", "Enter",
    slot, after, "Shift+Tab", "Shift+Tab", "Tab", "Tab", slot, flip, slot, slot, flip, slot, flip, flip, slot,
    after, "Shift+Tab", "Space", "Shift+Tab", "Space", "Shift+Tab", "Enter", "Tab", "Enter", "Tab", "Enter", "Tab",
    flip, flip, slot, flip, slot,
]
steps = [{"tree": True}]
for action in actions[1:]:
    op = {"click": action[6:]} if action.startswith("click ") else {"key": action}
    steps.extend([op, {"tree": True}])
scenario = out / "steps.json"
scenario.write_text(json.dumps(steps))
jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
        for theme in ("light", "dark") for scale in (1, 2)]
matrix = out / "matrix.json"
matrix.write_text(json.dumps(jobs))
env = ruvis_pin.environment(renderer)
result = subprocess.run([cli, "test", "-p", "rufluent-nav", "examples/nav/src/SplitLife.rv",
                         "--engine", "native", *ruvis_pin.renderer_args(renderer), "--matrix", matrix, "--json"],
                        capture_output=True, env=env)
(out / "trace.json").write_bytes(result.stdout)
(out / "stderr.log").write_bytes(result.stderr)
raw = json.loads(result.stdout)
assert result.returncode == 0 and raw["ok"], str(raw.get("diagnostics") or raw.get("cases"))[:400]
ruvis_pin.record_hosts(raw, renderer, env, out / "ruvis-pin.json", out / "trace.json")
report = dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), cases={}, issues=[], reference={})
for job, case in zip(jobs, raw["cases"], strict=True):
    key, data = job["id"], case["result"]
    assert case["id"] == key and data["ok"] and not case["exitCode"]
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(data["steps"]) == len(steps) and all(step["ok"] for step in data["steps"])
    source = (reference / (key + ".json")).read_bytes()
    report["reference"][key] = hashlib.sha256(source).hexdigest()
    react = json.loads(source)
    assert react["version"] == "9.75.0" and react["browser"] and not react["blocked"]
    assert (react["theme"], react["scale"]) == (job["theme"], job["scale"])
    rows = report["cases"][key] = []
    identities = {}
    trees = [step["elements"] for step in data["steps"] if step["action"] == "tree"]
    for i, (tree, expected, action) in enumerate(zip(trees, react["states"], actions, strict=True)):
        assert expected["index"] == i and expected["action"] == action
        buttons = expected["buttons"]
        assert [b["name"] for b in buttons] == ["Home", "Budget", "Open budget"] + (["Pin budget"] if expected["shown"] else [])
        assert all(b["tabIndex"] == 0 for b in buttons)
        assert expected["ax"] == [dict(name=b["name"], pressed=b["pressed"]) for b in buttons]
        visible = [n for n in tree if n["role"] == "Button" and n["label"] not in ("Before", "After", "Toggle slot", "Flip default")]
        visible.sort(key=lambda n: (n["layoutBounds"]["y"], n["layoutBounds"]["x"]))
        history, = [n["label"] for n in tree if (n.get("label") or "").startswith("Requests ")]
        focus = [n["label"] for n in tree if n["focused"]]
        for node in visible:
            identities.setdefault(node["id"], len(identities) + 1)
        observed = [dict(name=n["label"], id=identities[n["id"]], pressed=n.get("ariaPressed"),
                         current=n.get("current"), hidden=n["accessibilityHidden"], disabled=n["disabled"]) for n in visible]
        targets = [dict(name=b["name"], id=b["id"], pressed=None if b["pressed"] is None else b["pressed"] == "true",
                        current=b["current"], hidden=False, disabled=False) for b in buttons]
        rows.append(dict(action=action, focus=focus, history=history, buttons=observed))
        for field, wanted in (("focus", [expected["focus"]] if expected["focus"] else []),
                              ("history", expected["history"]), ("buttons", targets)):
            if rows[-1][field] != wanted:
                report["issues"].append([key, i, field, rows[-1][field], wanted])
    print(key, len(steps), "steps", len(rows), "states")
(out / "report.json").write_text(json.dumps(report, indent=2))
print(len(report["issues"]), "differences")
sys.exit(int(bool(report["issues"])))
