"""Native shared-model regression for ValueWrite. Run from the Rufluent workspace.

python tools/ime_shared.py CLI RUVIS_PATH
python tools/ime_shared.py --replay target/rust/cross893
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


ENTRY = "examples/events/src/ValueWrite.rv"
START = [
    {"focus": "Memo"}, {"key": "Control+a"}, {"type": "A"}, {"key": "Enter"},
    {"type": "B"}, {"advanceMs": 32}, {"tree": True}, {"click": "Reject"},
    {"focus": "Name"}, {"key": "Control+a"}, {"tree": True},
]
EDITS = {"regular": [{"type": "x"}], "echo": [{"ime": {"preedit": t}} for t in ("AB", "z")]}

# Native event history from the original multiline edit, through the blur of Memo.
TYPED = (
    "beforeinput:false:insertText:A:Base:0:4|input:false:insertText:A:A:1:1|"
    "beforeinput:false:insertLineBreak:~:A:1:1|input:false:insertLineBreak:~:A\n:2:2|"
    "beforeinput:false:insertText:B:A\n:2:2|input:false:insertText:B:A\nB:3:3|"
)
BLURRED = TYPED + "change:~:~:~:A\nB:3:3|"
REGULAR = BLURRED + "beforeinput:false:insertText:x:AB:0:2|input:false:insertText:x:x:1:1|"
ECHO = BLURRED + (
    "compositionstart:~:~:AB:AB:0:2|compositionupdate:~:~:AB:AB:0:2|"
    "beforeinput:true:insertCompositionText:AB:AB:0:2|input:true:insertCompositionText:AB:AB:2:2|"
)
REPLACED = ECHO + (
    "compositionupdate:~:~:z:AB:0:2|beforeinput:true:insertCompositionText:z:AB:0:2|"
    "input:true:insertCompositionText:z:z:1:1|"
)


def scenario(kind):
    steps = START.copy()
    for edit in EDITS[kind]:
        steps.extend([edit, {"advanceMs": 32}, {"tree": True}])
    return steps + [{"key": "Tab"}, {"tree": True}]


def snapshot(tree):
    editors = [n for n in tree if n.get("selection")]
    if len(editors) != 2 or {n["label"] for n in editors} != {"Name", "Memo"}:
        raise ValueError("Expected exactly one Name and one Memo editor")
    row = {"focus": [n["label"] for n in tree if n.get("focused")]}
    for node in editors:
        sel = node["selection"]
        row[node["label"]] = [sel[k] for k in ("display", "caret", "text", "composing")]
    for prefix in ("Range", "Model", "Requests", "Events"):
        line, = [n["text"] for n in tree if (n.get("text") or "").startswith(prefix + " ")]
        if not line.endswith("."):
            raise ValueError(f"Incomplete {prefix} record")
        row[prefix] = line[len(prefix) + 1:-1]
    row["ids"] = {n["label"]: n["id"] for n in editors}
    return row


def compare(key, kind, result, report):
    if not result.get("ok"):
        raise ValueError(f"{key}: {result.get('diagnostics', 'run failed')}")
    for field, expected in dict(backend="ruvis", engine="native", behavior="rust",
                                entry=ENTRY, requiresVm=False).items():
        if result[field] != expected:
            raise ValueError(f"{key}: unexpected {field}={result[field]!r}")
    steps = result["steps"]
    if [s["action"] for s in steps] != [next(iter(s)) for s in scenario(kind)] or not all(s["ok"] for s in steps):
        raise ValueError(f"{key}: wrong actions or unsuccessful step")
    rows = [snapshot(s["elements"]) for s in steps if s["action"] == "tree"]
    report["cases"][key] = rows
    ids = rows[0]["ids"]
    if None in ids.values() or len(set(ids.values())) != 2:
        raise ValueError(f"{key}: invalid editor identities")
    history = [TYPED, BLURRED] + ([REGULAR, REGULAR] if kind == "regular" else [ECHO, REPLACED, REPLACED])
    for i, (row, events) in enumerate(zip(rows, history, strict=True)):
        # Native selection.text tracks the underlying selection during preedit.
        # Range records the last input's DOM selection after the frame.
        composing = kind == "echo" and i == 2
        expected = {
            "ids": ids,
            "focus": ["Memo" if i in (0, len(rows) - 1) else "Name"],
            "Name": ["AB", 2, "AB" if i == 1 or composing else "", composing],
            "Memo": ["A\nB", 3, "", False],
            "Range": "3:3" if i < 2 else "2:2",
            "Model": "A\nB",
            "Requests": "A|A\n|A\nB|" + ("x|" if kind == "regular" and i >= 2 else ""),
            "Events": events,
        }
        for field, target in expected.items():
            if row[field] != target:
                report["issues"].append([key, i, field, row[field], target])


def replay(root, report):
    for kind in EDITS:
        if json.loads((root / f"{kind}.json").read_bytes()) != scenario(kind):
            raise ValueError(f"Unexpected {kind} scenario")
        compare(kind, kind, json.loads((root / f"{kind}-after.json").read_bytes()), report)


def run(cli, renderer, report):
    parent = Path("target/rust")
    parent.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="ime-shared-", dir=parent)).resolve()
    print(root, flush=True)
    report["cli"] = hashlib.sha256(cli.read_bytes()).hexdigest()
    jobs = []
    for kind in EDITS:
        path = root / f"{kind}.json"
        path.write_text(json.dumps(scenario(kind)), encoding="utf-8")
        for theme in ("light", "dark"):
            for scale in (1, 2):
                jobs.append(dict(id=f"{theme}-{scale}-{kind}", theme=theme, scale=scale, scenario=str(path)))
    matrix = root / "matrix.json"
    matrix.write_text(json.dumps(jobs), encoding="utf-8")
    proc = subprocess.run([cli, "test", "-p", "rufluent-events", ENTRY, "--engine", "native",
                           "--ruvis-path", renderer, "--matrix", matrix, "--json"], capture_output=True)
    (root / "trace.json").write_bytes(proc.stdout)
    (root / "stderr.log").write_bytes(proc.stderr)
    proc.check_returncode()
    data = json.loads(proc.stdout)
    if not data["ok"] or [c["id"] for c in data["cases"]] != [j["id"] for j in jobs]:
        raise ValueError("Failed or incomplete native matrix")
    for case in data["cases"]:
        key = case["id"]
        compare(key, key.rsplit("-", 1)[1], case["result"], report)
    (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path, nargs="?")
    parser.add_argument("renderer", type=Path, nargs="?")
    parser.add_argument("--replay", type=Path, help="Check the original two recorded traces without running a host")
    args = parser.parse_args()
    report = {"cases": {}, "issues": []}
    if args.replay and not (args.cli or args.renderer):
        replay(args.replay, report)
    elif args.cli and args.renderer and not args.replay:
        run(args.cli, args.renderer, report)
    else:
        parser.error("provide CLI RUVIS_PATH or --replay DIRECTORY")
    print(len(report["cases"]), "cases,", len(report["issues"]), "differences")
    if report["issues"]:
        print(json.dumps(report["issues"][:3]))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
