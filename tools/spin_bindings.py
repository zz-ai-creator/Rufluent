"""Check the request boundary between a spin model and its rounded display."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import io
import json
import sys
from pathlib import Path

from spin_semantics import validate
from visual_matrix import VisualMatrix, digest


SOURCE = Path("examples/spins/src/Bindings.rv")
FIELDS = [
    ["Rejected", 1.25, 1, 9, "reject"],
    ["Accepted", 1.25, 1, 9, "accept"],
    ["Rewritten", 1.25, 1, 9, "rewrite"],
    ["LocalText", 1.25, 1, 9, "local"],
    ["LocalStep", 1.25, 1, 9, "local"],
    ["Exact", 1, 1, 9, "reject"],
    ["Positive", 1.5, 1, 2, "reject"],
    ["Negative", -1.5, -9, -1, "reject"],
    ["SameBound", 1.75, 1.75, 9, "reject"],
]
NAMES = [field[0] for field in FIELDS]
PROFILES = [(theme, scale) for theme in ("light", "dark") for scale in (1, 2)]


def plan():
    routes = [
        "start focus Home Home =8 =1 Enter =1.25 Enter Enter =8 =1",
        "Home Home =8 =1 Enter ArrowUp Home",
        "Home Home =8 =1 Enter Home",
        "=1.25 Enter =8 =1 Enter Home",
        "Home Home ArrowUp Home",
        "Home =8 =1 Enter",
        "End End ArrowDown",
        "End End ArrowDown",
        "Home ArrowDown ArrowUp",
    ]
    rows, steps = [], []
    for name, route in zip(NAMES, routes, strict=True):
        for token in [*route.split(), "Tab"]:
            if token == "start":
                action = {"start": True}
            elif token.startswith("="):
                action = {"replace": token[1:]}
                steps.extend([{"key": "Control+a"}, {"type": token[1:]}])
            else:
                action = {"focus": name} if token == "focus" else {"key": token}
                steps.append(action)
            rows.append(dict(name=name, action=action))
            steps.append({"tree": True})
    return rows, steps


def reference(root, rows):
    assert digest(root / "source.cjs") == digest(Path("tools/reference/spin_bindings.cjs"))
    web = json.loads((root / "reference.json").read_bytes())
    assert web["version"] == "9.75.0" and web["browser"].startswith("159.")
    assert web["fields"] == FIELDS and web["plan"] == rows
    states = web["states"]
    assert set(states) == {f"{theme}-{scale}" for theme, scale in PROFILES}
    for records in states.values():
        assert records == states["light-1"]
        assert len(records) == 57 and sum(len(r["requests"]) for r in records) == 21
        for item, record in zip(rows, records, strict=True):
            name, action = item["name"], item["action"]
            focus = None if "start" in action else name
            if action.get("key") == "Tab":
                focus = (NAMES + ["Done"])[NAMES.index(name) + 1]
            assert record["active"] == focus
            for field, entry in zip(FIELDS, record["inputs"], strict=True):
                assert [entry[k] for k in ("name", "min", "max")] == [field[0], field[2], field[3]]
                assert entry["focused"] == (field[0] == focus)
                assert isinstance(entry["raw"], str) and float(entry["raw"]) == entry["now"]
                assert len(entry["disabled"]) == 2
                if entry["focused"]:
                    a, b = entry["selection"]
                    assert entry["value"].isascii() and 0 <= a <= b <= len(entry["value"])
                else:
                    assert entry["selection"] is None
            for req in record["requests"]:
                assert req["name"] == name and (req["text"] is None) != (req["value"] is None)
                assert req["type"] == ("blur" if action.get("key") == "Tab" else "keydown")
    return states


def message(tree, prefix):
    value, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix)]
    assert value.endswith(".")
    return value[len(prefix):-1]


def changes(trace):
    if not trace:
        return []
    assert trace.endswith(";")
    result = []
    for change in trace[:-1].split(";"):
        name, edge, kind, payload = change.split("|")
        assert kind in ("T", "N") and name in NAMES
        result.append(dict(name=name, type=edge,
                           text=bytes.fromhex(payload).decode() if kind == "T" else None,
                           value=float(payload) if kind == "N" else None))
    return result


def observe(tree, history):
    controls = sorted((n for n in tree if n["role"] in ("SpinButton", "Button")), key=lambda n: n["template"])
    assert len(controls) == 3 * len(NAMES) + 1 and controls[-1]["label"] == "Done"
    inputs = []
    for i in range(0, len(controls) - 1, 3):
        node, up, down = controls[i:i+3]
        validate(node)
        assert up["label"] == "Increment value" and down["label"] == "Decrement value"
        sel = node["selection"]
        assert sel["display"].isascii() and sel["display"] == node["value"]
        extent = None
        if node["focused"]:
            if sel["text"] == "":
                extent = [sel["caret"]] * 2
            elif sel["text"] == sel["display"] and sel["caret"] in (0, len(sel["text"])):
                extent = [0, len(sel["text"])]
            else:
                extent = sel
        inputs.append(dict(name=node["label"], value=node["value"], focused=node["focused"],
                           raw=node["ariaValueNow"], text=node["valueText"], now=node["valueNow"],
                           min=node["valueMin"], max=node["valueMax"], disabled=[up["disabled"], down["disabled"]],
                           selection=extent, ax=node["accessibleValueNow"], axText=node["accessibleValueText"]))
    focus = [n["label"] for n in tree if n.get("focused")]
    active = focus[0] if len(focus) == 1 else focus or None
    trace = message(tree, "Requests ")
    assert trace.startswith(history)
    return dict(active=active, accepted=float(message(tree, "Accepted ")), rewritten=float(message(tree, "Rewritten ")),
                requests=changes(trace[len(history):]), inputs=inputs), trace


def compare(result, key, steps, records, report, mode):
    assert result["ok"] and result["execution"] == mode and result["behavior"] == "rust" and not result["requiresVm"]
    for step, action in zip(result["steps"], steps, strict=True):
        assert step["ok"] and [step["action"]] == list(action)
    trees = [s["elements"] for s in result["steps"] if s["action"] == "tree"]
    history = ""
    observed = report["cases"][key] = []
    for index, (tree, expected) in enumerate(zip(trees, records, strict=True)):
        actual, history = observe(tree, history)
        observed.append(actual)
        for field in ("active", "accepted", "rewritten", "requests"):
            if actual[field] != expected[field]:
                report["issues"].append([key, index, field, actual[field], expected[field]])
        for before, after in zip(expected["inputs"], actual["inputs"], strict=True):
            assert before.keys() == after.keys()
            for field, value in after.items():
                if value != before[field]:
                    report["issues"].append([key, index, before["name"] + "." + field, value, before[field]])


def bindings(matrix, release):
    root, report = matrix.args.reference, matrix.report
    rows, steps = plan()
    states = reference(root, rows)
    report["reference"] = digest(root / "reference.json")
    report["plan"] = rows
    report["execution"] = "static-rust" if release else "rust-view"
    if matrix.args.recheck:
        old = json.loads((matrix.root / "report.json").read_bytes())
        assert all(old[k] == report[k] for k in ("reference", "plan", "execution"))
    for theme, scale in PROFILES:
        matrix.add(f"{theme}-{scale}", theme, scale, steps, "reduce")
    for key, result in matrix.run(source=SOURCE, release=release).items():
        compare(result, key, steps, states[key], report, report["execution"])
    report["byField"] = dict(Counter(item[2] for item in report["issues"]))
    matrix.finish()
    print(len(states), "profiles", len(steps) * len(states), "steps", len(rows) * len(states), "observations")
    print(len(report["issues"]), "differences", report["byField"])
    return int(bool(report["issues"]))


def precision(args, root):
    """Use the unchanged Precision scorer in-process, with no live mode in this path."""
    import spin_precision

    saved = sys.argv
    output = io.StringIO()
    try:
        sys.argv = [spin_precision.__file__, str(args.cli), str(args.renderer), str(args.precision_reference),
                    "--recheck", str(root)]
        with redirect_stdout(output):
            code = spin_precision.main()
    finally:
        sys.argv = saved
    print(output.getvalue(), end="")
    return Path(output.getvalue().splitlines()[0]), code


def receipt(name, root, out, code, ref):
    """VisualMatrix verifies the binary, fixture, renderer path, jobs and their raw results."""
    saved = json.loads((root / "report.json").read_bytes())
    report = json.loads((out / "report.json").read_bytes())
    if report.pop("rechecked") != str(root) or report != saved:
        raise ValueError(f"{name} report differs from the original at {root}")
    cap = json.loads((root / "capture.json").read_bytes())
    if code != int(bool(saved["issues"])) or cap["cli"] != saved["cli"]:
        raise ValueError(f"Inconsistent {name} status or CLI at {root}")
    source = "source.cjs" if name == "bindings" else "source.jsx"
    here = Path(__file__)
    tools = [here, here.with_name("visual_matrix.py"),
             here.with_name("spin_semantics.py" if name == "bindings" else "spin_precision.py")]
    record = dict(original=str(root), output=str(out), capture=digest(root / "capture.json"),
                  report=digest(root / "report.json"), cli=cap["cli"], renderer=cap["renderer"],
                  release=cap.get("release", False), fixture=cap["source"], reference=saved["reference"],
                  browserSource=digest(ref / source), scorers={p.name: digest(p) for p in tools},
                  profiles=len(saved["cases"]), observations=sum(map(len, saved["cases"].values())),
                  issues=len(saved["issues"]), code=code)
    # A standalone VisualMatrix receipt does not pin the library. If this workspace
    # has a staging manifest, record and verify its original component and scorer.
    workspace = root.parents[2]
    manifest = workspace.parent / "inputs.json"
    if workspace.name == "work" and manifest.is_file() and root.parent == workspace / "target/rust":
        hashes = json.loads(manifest.read_bytes())
        paths = ["crates/rufluent/src/RSpinButton.rv", f"tools/spin_{name}.py"]
        for rel in paths:
            if hashes[rel] != digest(workspace / rel):
                raise ValueError(f"Changed input {rel} for {root}")
        record["stagedInputs"] = {rel: hashes[rel] for rel in paths}
        record["manifest"] = digest(manifest)
    return record


def rechecks(args):
    captures = [p.resolve() for p in args.recheck]
    other = [p.resolve() for p in args.precision_recheck]
    if other and (args.release or len(other) != len(captures)):
        raise ValueError("Precision requires one development capture per Bindings capture")
    if len(set(captures + other)) != len(captures) + len(other):
        raise ValueError("Duplicate capture")
    if other and any(a.parent != b.parent for a, b in zip(captures, other, strict=True)):
        raise ValueError("Pair each Precision capture with Bindings from the same workspace")
    rows = []
    for index, root in enumerate(captures):
        argv = [str(args.cli), str(args.renderer), str(args.reference), "--recheck", str(root)]
        matrix = VisualMatrix("spins", argv, prefix="spin-bindings")
        if matrix.args.recheck is None or matrix.root != root:
            raise ValueError("Expected an offline capture")
        code = bindings(matrix, args.release)
        entry = {"bindings": receipt("bindings", root, matrix.out, code, args.reference)}
        if other:
            out, code = precision(args, other[index])
            entry["precision"] = receipt("precision", other[index], out, code, args.precision_reference)
        rows.append(entry)
    code = int(any(r["code"] for row in rows for r in row.values()))
    summary = Path(rows[0]["bindings"]["output"]) / "batch.json"
    summary.write_text(json.dumps(dict(groups=rows, code=code), indent=2), encoding="utf8")
    print("Verified", len(rows), "groups", summary)
    return code


def main(argv=None):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--recheck", action="append", type=Path, default=[], help="Replay one capture, repeatable")
    parser.add_argument("--precision-reference", type=Path)
    parser.add_argument("--precision-recheck", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    if bool(args.precision_reference) != bool(args.precision_recheck) or (args.precision_recheck and not args.recheck):
        parser.error("Pass --precision-reference and --precision-recheck together with --recheck")
    if args.recheck:
        return rechecks(args)
    matrix = VisualMatrix("spins", list(map(str, (args.cli, args.renderer, args.reference))), prefix="spin-bindings")
    return bindings(matrix, args.release)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, RuntimeError, KeyError, IndexError, TypeError) as exc:
        print("Invalid SpinButton evidence:", repr(exc), file=sys.stderr)
        raise SystemExit(2)
