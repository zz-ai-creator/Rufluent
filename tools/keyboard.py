"""Prepare React-derived scenarios and replay one control at a time."""
import argparse
import json
from pathlib import Path
import preview

from evidence import digest

root = Path(".local/m10")
matrix = Path("examples/events/keyboard.json")
reference = root / "keyboard-react.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")


def scenarios(control, trace):
    fields = {"button": ["events"], "input": ["value", "events"],
              "select": ["value", "events", "open"]}[control]
    for field in fields:
        steps = [{"click":"Name"}] if control == "input" else []
        for state in trace:
            steps.append({"key":state["key"]})
            if "focus" in state:
                steps.append({"assertFocused":state["focus"]})
            events = state["events"]
            if field == "open":
                steps.append({"assertVisible" if state["open"] else "assertHidden":"Automatic"})
                continue
            if field == "value":
                value = state["value"]
                text = "Alex / "+value if control == "select" else "Value["+value+"]"
            elif control == "select":
                text = f"Changes {len(events)} / {events[-1] if events else 'None'}"
            else:
                text = " ".join(["Events", *events])
            steps.append({"assertVisible":text})
        yield field, steps


def prepare():
    groups, ref = read(matrix), read(reference)
    if ref["version"] != "9.75.0" or set(ref["cases"]) != {
            f"{c}/{n}" for c, group in groups.items() for n in group}:
        raise ValueError("React reference does not cover the keyboard matrix")
    for control, group in groups.items():
        for name, keys in group.items():
            trace = ref["cases"][control+"/"+name]
            if not keys or [s["key"] for s in trace] != keys:
                raise ValueError("Unexpected trace for "+name)
            for field, steps in scenarios(control, trace):
                path = root/f"keyboard-{control}-{name}-{field}.json"
                write(path,steps)
                yield control, name, field, path, trace


def emissions(control, events):
    expected = []
    for event in events:
        if control == "button":
            expected.append(("pressed", [event]))
        elif control == "input":
            if not event.startswith("[") or not event.endswith("]"):
                raise ValueError("Invalid React input event")
            expected.append(("update:modelValue", [event[1:-1]]))
        else:
            expected.extend([("update:modelValue", [event]), ("change", [event])])
    return expected


def matches(control, trace, actual):
    return ([(e["name"],e["args"]) for e in actual] == emissions(control,trace[-1]["events"])
            and all(e["sequence"] == index and isinstance(e["site"],int) and e["key"] == ""
                    for index,e in enumerate(actual,1)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", choices=("button","input","select"))
    parser.add_argument("--cli")
    parser.add_argument("--ruvis")
    parser.add_argument("--engine",choices=("quickjs","v8"),default="quickjs")
    args = parser.parse_args()
    runs = list(prepare())
    if not args.control and not args.cli and not args.ruvis:
        print(f"Prepared {len(runs)} scenarios. Native execution pending.")
        return
    if not all((args.control,args.cli,args.ruvis)):
        parser.error("Replay requires --control, --cli and --ruvis")
    entry = Path("examples/fields/App.ruvue" if args.control=="select" else "examples/events/App.ruvue")
    sources = [Path("tools/keyboard.py"),matrix,entry,Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue"),
               *(Path("tools/reference")/s for s in ("keyboard.cjs","app.jsx","events.jsx","package-lock.json"))]
    ref = read(reference)
    report = dict(engine=args.engine, browser=ref["browser"],version=ref["version"],
                  sources={p.as_posix():digest(p) for p in sorted(sources)}, nativeFocusVerified=None,
                  cliSha256=digest(Path(args.cli)),cases={})
    failed = False
    for control, name, field, path, trace in runs:
        if control != args.control:
            continue
        result = preview.run([args.cli,"test",str(entry),"--scenario",str(path),"--backend","ruvis",
                                 "--ruvis-path",args.ruvis,"--engine",args.engine,"--json"],
                                capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        message = None
        if result.returncode or not data["ok"]:
            message = data["diagnostics"][0]["message"]
            if not message.startswith("Step "):
                raise RuntimeError(message)
            failed = True
        elif len(data["steps"]) != len(read(path)) or not all(s["ok"] for s in data["steps"]):
            raise RuntimeError("Incomplete keyboard trace")
        actual = data.get("events")
        if message is None and (not isinstance(actual,list) or not matches(control,trace,actual)):
            message = "Component emissions differ from the React event sequence"
            failed = True
        case = report["cases"].setdefault(name, dict(react=trace, checks={}))
        case["checks"][field] = dict(firstFailure=message, emissions=actual)
        print(name,field,message or "matched",flush=True)
    report["nativeFocusVerified"] = not failed
    write(Path(f"catalog/keyboard-{args.control}-{args.engine}.json"),report)
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
