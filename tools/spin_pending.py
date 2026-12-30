"""Compare display text in local, controlled and omitted-value spin editors."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

if not __debug__:
    raise RuntimeError("Assertions required")

names = {"defaultNull": "D", "controlledNull": "C", "missing": "M"}
actions = ["focus", "type 6", "Escape", "ArrowUp", "End", "Home"]


def read_reference(folder, job):
    source = json.loads((folder / (job["id"] + ".json")).read_bytes())
    assert source["version"] == "9.75.0" and source["browser"]
    assert source["theme"] == job["theme"] and source["scale"] == job["scale"]
    expected = []
    history = ""
    sequence = [(name, action) for name in names for action in actions]
    for (name, action), row in zip(sequence, source["rows"], strict=True):
        assert (name, action) == (row["name"], row["action"])
        assert row["focused"] is True and len(row["disabled"]) == 2
        assert row["text"] == ("Pending" if name == "controlledNull" else None)
        assert row["axText"] == row["value"]
        if row["now"] is None:
            assert row["ax"] == 0 and name != "missing" and action == "focus"
        else:
            assert row["ax"] == max(3, min(7, int(row["now"])))
        assert len(row["requests"]) == int(action in ("ArrowUp", "End", "Home"))
        for who, kind, number, text in row["requests"]:
            assert who == name and kind == "keydown" and type(number) is int and text is None
            history += f"{names[name]}[{number}]"
        expected.append(dict(name=name, action=action, value=row["value"], now=row["now"],
                             text=row["text"], ax=row["ax"], axText=row["axText"],
                             disabled=row["disabled"], focused=row["focused"], history=f"History {history}."))
    return expected


def compare(trees, references, key, report):
    rows = []
    for index, (tree, expected) in enumerate(zip(trees, references, strict=True)):
        history, = [n["text"] for n in tree if (n.get("text") or "").startswith("History ")]
        fields = sorted((n for n in tree if n["role"] in ("SpinButton", "Button")), key=lambda n: n["template"])
        assert len(fields) == 9
        pos = 3 * list(names).index(expected["name"])
        node, up, down = fields[pos:pos+3]
        assert node["role"] == "SpinButton" and node["label"] == expected["name"]
        assert up["label"] == "Increment value" and down["label"] == "Decrement value"
        raw, ax = node["ariaValueNow"], node["accessibleValueNow"]
        assert (ax is None) == (raw is None)
        assert node["valueNow"] == (None if raw is None else int(raw))
        observed = dict(name=node["label"], action=expected["action"], value=node["selection"]["display"],
                        now=raw, text=node["valueText"], ax=ax, axText=node["accessibleValueText"],
                        disabled=[up["disabled"], down["disabled"]], focused=node["focused"], history=history)
        for field, value in expected.items():
            if observed[field] != value:
                report["issues"].append([key, index, expected["name"], field, observed[field], value])
        rows.append(observed)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--spin-ax", type=Path, help="Also run the Rust adapter on every numeric reading.")
    args = parser.parse_args()
    cli, renderer, reference = args.cli, args.renderer, args.reference
    root = Path(tempfile.mkdtemp(dir="target/rust", prefix="spin-pending-")).resolve()
    print(root, flush=True)
    steps = []
    for name in names:
        steps.extend([{"focus": name}, {"tree": True}, {"key": "Control+a"}, {"type": "6"}, {"tree": True}])
        for action in actions[2:]:
            steps.extend([{"key": action}, {"tree": True}])
    scenario = root / "scenario.json"
    scenario.write_text(json.dumps(steps))
    jobs = [dict(id=f"{theme}-{scale}", theme=theme, scale=scale, scenario=str(scenario))
            for theme in ("light", "dark") for scale in (1, 2)]
    expected = {job["id"]: read_reference(reference, job) for job in jobs}
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps(jobs))
    proc = subprocess.run([cli, "test", "-p", "rufluent-spins", "examples/spins/src/Pending.rv",
                           "--engine", "native", "--ruvis-path", renderer, "--matrix", matrix, "--json"],
                          capture_output=True)
    (root / "trace.json").write_bytes(proc.stdout)
    (root / "stderr.log").write_bytes(proc.stderr)
    data = json.loads(proc.stdout)
    assert proc.returncode == 0 and data["ok"], str(data.get("diagnostics"))[:500]
    report = dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), cases={}, issues=[])
    for job, case in zip(jobs, data["cases"], strict=True):
        key, result = job["id"], case["result"]
        assert case["id"] == key and result["ok"] and result["behavior"] == "rust" and not result["requiresVm"]
        assert len(result["steps"]) == len(steps) and all(s["ok"] for s in result["steps"])
        trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
        before = len(report["issues"])
        report["cases"][key] = compare(trees, expected[key], key, report)
        print(key, len(steps), "steps", len(trees), "readings", len(report["issues"])-before, "strict failures")
    print("Strict failures", len(report["issues"]))
    if args.spin_ax:
        from spin_projection import compare as compare_numbers

        samples = [(row["now"], row["ax"], ref["ax"])
                   for key, rows in report["cases"].items()
                   for row, ref in zip(rows, expected[key], strict=True)]
        scores = compare_numbers(args.spin_ax, samples)
        assert scores["strict"] == sum(issue[3] == "ax" for issue in report["issues"])
        report["numericDifferences"] = dict(scores)
        report["adapter"] = hashlib.sha256(args.spin_ax.read_bytes()).hexdigest()
    (root / "report.json").write_text(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["issues"])))


if __name__ == "__main__":
    main()
