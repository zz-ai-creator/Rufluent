"""Compare live SpinButton keys, requests and model commits with Fluent."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


NAMES = ("Local", "Accepted", "Rejected", "Model")
KEYS = ("ArrowUp", "ArrowDown", "PageUp", "PageDown", "End", "ArrowUp", "Home", "ArrowDown", "Enter")
PHASES = ("keydown", "keyup")
BINDINGS = {"Accepted": 0, "Model": 1}


def plan():
    actions, readings = [], []
    for name in NAMES:
        actions.extend([{"focus": name}, {"key": "ArrowLeft"}, {"tree": True}])
        readings.append((name, "start", None))
        for key in KEYS:
            if key == "Enter":
                actions.extend([{"key": "Control+a"}, {"type": "3.5"}, {"tree": True}])
                readings.append((name, "type 3.5", None))
            for phase, edge in zip(PHASES, ("keyDown", "keyUp"), strict=True):
                actions.extend([{edge: key}, {"tree": True}])
                readings.append((name, key, phase))
    return actions, readings


def load_reference(folder, job, readings):
    data = json.loads((folder / (job["id"] + ".json")).read_bytes())
    assert data["version"] == "9.75.0" and data["browser"]
    assert (data["theme"], data["scale"]) == (job["theme"], job["scale"])
    for row, (name, action, phase) in zip(data["rows"], readings, strict=True):
        assert (row["name"], row["action"], row["phase"]) == (name, action, phase)
        event = row["event"]
        if phase:
            assert (event["target"], event["key"], event["phase"]) == (name, action, phase)
            assert event["prevented"] is (phase == "keydown" and action in ("PageUp", "PageDown"))
        else:
            assert event is None
        for stage in [row["after"]] + ([event] if event else []):
            assert stage["active"] == name and stage["value"].isascii()
            assert isinstance(stage["raw"], str)
            a, b = stage["selection"]
            assert 0 <= a == b <= len(stage["value"])
        for request in row["requests"]:
            assert request["name"] == name and request["type"] == phase == "keydown"
        if action == "Enter" and phase == "keydown":
            assert row["requests"] == [dict(name=name, type=phase, value=None, displayValue="3.5")]
    return data["rows"]


def message(tree, prefix):
    text, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
    assert text.endswith(".")
    return text[len(prefix):-1]


def document(text):
    if not text:
        return 0, None
    count, phase, key, target, prevented, value, raw, active, a, b = text.split(":")
    assert prevented in ("true", "false")
    selection = None if a == "~" else [int(a), int(b)]
    return int(count), dict(phase=phase, key=key, target=target, prevented=prevented == "true",
                            active=active, value=value, raw=None if raw == "~" else raw, selection=selection)


def updates(text):
    result = []
    while text:
        token = re.match(r"([LARM])([NT])\[([^\]]*)\]", text)
        assert token, text
        who, kind, data = token.groups()
        result.append(dict(name=next(name for name in NAMES if name.startswith(who)),
                           channel="value" if kind == "N" else "displayValue",
                           data=float(data) if kind == "N" else data))
        text = text[token.end():]
    return result


def compare(profile, trees, reference, issues):
    rows = []
    history, count = "", 0
    for index, (tree, row) in enumerate(zip(trees, reference, strict=True)):
        name, action, phase = row["name"], row["action"], row["phase"]

        def check(field, rust, react):
            if rust != react:
                issues.append([profile, index, name, action, phase, field, rust, react])

        delivered, event = document(message(tree, "Document "))
        count += int(bool(phase))
        check("delivered", delivered, count)
        if phase:
            for field, value in row["event"].items():
                check("event." + field, (event or {}).get(field), value)
        editor, = [n for n in tree if n.get("role") == "SpinButton" and n.get("label") == name]
        focused = [n.get("label") for n in tree if n.get("focused")]
        sel = editor["selection"]
        # The reference is ASCII and all measured selections are collapsed.
        extent = [sel["caret"]] * 2 if not sel["text"] else sel
        after = dict(active=focused[0] if len(focused) == 1 else focused, value=sel["display"],
                     raw=editor["ariaValueNow"], selection=extent)
        for field, value in row["after"].items():
            check("after." + field, after[field], value)
        current = message(tree, "Requests ")
        assert current.startswith(history)
        emitted = updates(current[len(history):])
        history = current
        requested = row["requests"]
        # Model uses a literal v-model:value. Observe its bound number separately.
        # Never turn a displayValue request into an inferred numeric request.
        want = [dict(name=req["name"], channel=kind, data=req[kind])
                for req in requested for kind in ("value", "displayValue")
                if req[kind] is not None and not (name == "Model" and kind == "value")]
        check("observedUpdates", emitted, want)
        bound = list(map(float, message(tree, "Bound ").split(":")))
        assert len(bound) == len(row["bound"]) == 2
        if name in BINDINGS:
            slot = BINDINGS[name]
            check("bound." + name, bound[slot], row["bound"][slot])
        rows.append(dict(name=name, action=action, phase=phase, event=event if phase else None,
                         after=after, rustUpdates=emitted, reactRequests=requested,
                         rustBound=bound, reactBound=row["bound"]))
    return rows


def main():
    import ruvis_pin

    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--text-commit", action="store_true")
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-key-values-")).resolve()
    print(root, flush=True)
    actions, readings = plan()
    if args.text_commit:
        actions.insert(0, {"click": "Use text commits"})
    scenario = root / "scenario.json"
    scenario.write_text(json.dumps(actions))
    jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
            for theme in ("light", "dark") for scale in (1, 2)]
    references = {job["id"]: load_reference(args.reference, job, readings) for job in jobs}
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    env = ruvis_pin.environment(args.renderer)
    cmd = [args.cli, "test", "-p", "rufluent-spins", "examples/spins/src/KeyValues.rv",
           "--engine", "native", *ruvis_pin.renderer_args(args.renderer), "--matrix", matrix, "--json"]
    if args.release:
        cmd.append("--release")
    proc = subprocess.run(cmd, capture_output=True, env=env)
    (root / "trace.json").write_bytes(proc.stdout)
    (root / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
    ruvis_pin.record_hosts(data, args.renderer, env, root / "ruvis-pin.json", root / "trace.json")
    mode = "static-rust" if args.release else "rust-view"
    report = dict(cli=hashlib.sha256(args.cli.read_bytes()).hexdigest(), execution=mode, textCommit=args.text_commit, cases={}, issues=[])
    for job, case in zip(jobs, data["cases"], strict=True):
        key, result = job["id"], case["result"]
        assert case["id"] == key and case["exitCode"] == 0 and result["ok"]
        assert result["execution"] == mode and result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == len(actions) and all(s["ok"] for s in result["steps"])
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        start = len(report["issues"])
        report["cases"][key] = compare(key, trees, references[key], report["issues"])
        print(key, len(actions), "steps", len(trees), "readings", len(report["issues"]) - start, "differences")
    report["byField"] = dict(Counter(i[5] for i in report["issues"]))
    (root / "report.json").write_text(json.dumps(report, indent=2))
    print(report["byField"])
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
