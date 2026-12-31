"""Verify controlled search suffix interactions against the fixed editor fixture."""
import argparse
import json
from pathlib import Path

from editor_content import NAMES
from editor_content_reference import verify
from ruvis_pin import check_record


def scenario(states):
    actions, checkpoints = [], []
    for state in states[:-1]:
        actions.extend(state["actions"])
        focused = [row for row in state["rows"] if row["focused"]]
        if not focused:
            continue
        row, = focused
        x, y, w, h = row["dismiss"]["box"]
        center = [x + w / 2, y + h / 2]
        click = [{"pointerMove": center}, {"pointerDown": center},
                 {"pointerUp": center}, {"pointerMove": [1, 1]}]
        for steps, value in [([], "125"), (click, ""), ([{"type": "q"}], "q"),
                             ([{"key": "Escape"}], ""), ([{"type": "125"}], "125")]:
            actions.extend(steps)
            checkpoints.append((len(actions), row["name"], value))
            actions.append({"tree": True})
    actions.append({"tree": True})
    return actions, checkpoints


def check_tree(elements, name, value, identities):
    fields = [node for node in elements if node["type"] == "input"]
    by_name = {node["label"]: node for node in fields}
    if len(fields) != len(NAMES) or by_name.keys() != NAMES:
        raise ValueError("Missing or duplicate input")
    ids = {key: node["id"] for key, node in by_name.items()}
    if len(set(ids.values())) != len(ids) or (identities and identities != ids):
        raise ValueError("Editor identity changed")
    if [node["id"] for node in elements if node["focused"]] != [ids[name]]:
        raise ValueError(f"Expected focus on {name}")
    target = by_name[name]
    if target["role"] != "SearchBox" or target["selection"]["display"] != value:
        raise ValueError(f"Search role or displayed value changed for {name}")
    for key, field in by_name.items():
        if field["value"] != (value if key == name else "125"):
            raise ValueError(f"Unexpected value of {key}")
    return ids


def audit(root, reference):
    verify(reference)
    check_record(root / "trace.pin.json", root / "trace.json")
    cases = json.loads((root / "trace.json").read_bytes())["cases"]
    if [case["id"] for case in cases] != ["light-1", "light-2"]:
        raise ValueError("Expected both native scales")
    for scale, case in enumerate(cases, 1):
        result = case["result"]
        if case["exitCode"] or not result["ok"] or result["behavior"] != "rust" or result["requiresVm"]:
            raise ValueError("Expected a successful Rust host")
        states = json.loads((reference / f"light-{scale}.json").read_bytes())["states"]
        actions, checkpoints = scenario(states)
        if actions != json.loads((root / f"{scale}.json").read_bytes()) or len(checkpoints) != 60:
            raise ValueError("Scenario differs from the archived editor inputs")
        for step, action in zip(result["steps"], actions, strict=True):
            key, = action
            if not step["ok"] or step["action"] != key:
                raise ValueError(f"Expected successful {key}")
        ids = {}
        for index, name, value in checkpoints:
            ids = check_tree(result["steps"][index]["elements"], name, value, ids)
        check_tree(result["steps"][-1]["elements"], name, value, ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    audit(args.root, args.reference)
