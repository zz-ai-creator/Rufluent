"""Compare recorded browser changes with successful native event assertions."""
import hashlib
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Assertions required")
web, native = map(Path, sys.argv[1:])
report = json.loads((native / "report.json").read_bytes())
results = {}
for key in ("light-1", "light-2", "dark-1", "dark-2"):
    reference = web / f"{key}.json"
    browser = json.loads(reference.read_bytes())
    assert browser["version"] == "9.75.0"
    trace = browser["trace"]
    actions = json.loads((native / f"{key}-events.json").read_bytes())
    run = json.loads((native / f"{key}-events.trace.json").read_bytes())
    assert run["ok"] and not run["requiresVm"] and run["behavior"] == "rust"
    assert len(actions) == len(run["steps"]) == report["cases"][key]
    for action, result in zip(actions, run["steps"], strict=True):
        assert result["ok"] and list(action) == [result["action"]], (action, result)
    # Compare the native DOM trace. React also supplies a separate callback payload.
    events, changes, attempts, order = "Events", "Changes", "Attempts", "Order "
    for row in trace:
        if row[0] == "before":
            if row[3]:
                changes += " blocked"
        elif row[0] == "component":
            _, kind, target, value, payload = row
            assert kind == "input" and value == payload
            assert target in ("name", "rejected")
        elif row[0] == "save":
            assert row[1] == "click"
            events += " click-save"
        elif row[0] in ("input", "change"):
            if row[1] == "name":
                events += " " + row[0] + "-name"
                if row[0] == "input":
                    changes += " " + row[2]
                    order += "I"
                else:
                    order += "CF"
            else:
                assert row[1] == "rejected" and row[0] == "input"
                attempts += f" update-{row[2]} input-{row[2]}"
        else:
            raise AssertionError(row)
    for value in (events, changes, attempts, order):
        assert {"assertVisible": value + "|end"} in actions, (key, value)
    assert [a["assertVisible"] for a in actions[-3:]] == [v + "|end" for v in (events, changes, order)]
    line_reference = web / f"{key}-lines.json"
    lines = json.loads(line_reference.read_bytes())
    summary = "Breaks"
    accepted = ""
    for kind, input_type, data, cancelable, prevented, value in lines:
        assert cancelable == (kind == "beforeinput")
        if kind == "input":
            assert not prevented
            accepted = value
            summary += f" {input_type}-{data if data is not None else 'null'}"
        else:
            assert kind == "beforeinput" and value == accepted
            if prevented:
                assert input_type == "insertLineBreak" and data is None
                summary += " blocked"
                assert {"assertVisible":summary+"|end"} in actions
    assert {"assertVisible":summary+"|end"} in actions
    assert {"assertSelection":{"label":"Memo","display":accepted,"caret":len(accepted)}} in actions
    commits = json.loads((web / f"{key}-commits.json").read_bytes())
    assert commits == {"counts":[0,1,1],"events":[["change",True,False,accepted]]}
    inputs = " input" * sum(row[0]=="input" for row in lines)
    assert [a["assertVisible"] for a in actions if a.get("assertVisible","").startswith("Memo events")] == [
        "Memo events" + inputs + " change form"*count + "|end" for count in commits["counts"]]
    path = web / f"{key}-propagation.json"
    propagation = json.loads(path.read_bytes())
    assert len(propagation) == 30
    bubbles = "Bubble"
    observed = ""
    for target, kind, phase, interface, current, bubbling, cancelable, value in propagation:
        assert current and bubbling and not cancelable
        assert interface == ("InputEvent" if kind == "input" else "Event")
        if target == "name":
            if kind == "input" and phase == "root":
                observed += "I"
            elif kind == "change" and phase != "body":
                observed += {"root":"C", "form":"F"}[phase]
        if kind == "input" and phase == "form":
            editor = "memo-editor" if target == "memo" else target
            bubbles += " " + editor + "-" + value.replace("\n", "/")
    assert order == "Order " + observed
    assert {"assertVisible":bubbles+"|end"} in actions
    results[key] = dict(propagation=hashlib.sha256(path.read_bytes()).hexdigest(),commits=commits,lineEvents=len(lines),lineReference=hashlib.sha256(line_reference.read_bytes()).hexdigest(),
                        browser=browser["browser"], reference=hashlib.sha256(reference.read_bytes()).hexdigest(),
                        steps=len(actions), events=events, changes=changes, attempts=attempts, order=order)
    print(key, len(trace), len(actions))
(native / "parity.json").write_text(json.dumps(results, indent=2))
