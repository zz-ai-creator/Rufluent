"""Compare dynamic combobox disable/restore against combobox_toggle.cjs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ENTRY = Path("examples/comboboxes/src/ToggleDisabled.rv")
ACTIONS = ("focus Control+g Tab Shift+Tab Control+j Control+g Tab Tab Tab "
           "Shift+Tab Shift+Tab Shift+Tab Control+g Tab Shift+Tab Control+g Tab Tab Enter Escape").split()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def decode(raw):
    if not raw["ok"] or len(raw["steps"]) != 3 * len(ACTIONS):
        raise ValueError("incomplete toggle replay")
    first = None
    states = []
    for step in raw["steps"][2::3]:
        nodes = step["elements"]
        arrow, = [n for n in nodes if n["role"] == "Button" and n["label"] == "Open Colors"]
        editor, = [n for n in nodes if n["role"] == "EditableComboBox"]
        history, = [n["text"] for n in nodes if (n.get("text") or "").startswith("History ")]
        clicks, = [n["text"] for n in nodes if (n.get("text") or "").startswith("Clicks ")]
        focused, = [n["label"] for n in nodes if n["focused"]] or [None]
        if first is None:
            first = arrow["id"]
        if first is None or editor["expanded"] != arrow["expanded"]:
            raise ValueError("missing button identity or conflicting expanded flags")
        states.append(dict(focused=focused, same=first == arrow["id"], disabled=editor["disabled"],
                           arrowDisabled=arrow["disabled"], expanded=editor["expanded"],
                           history=history, clicks=int(clicks.removeprefix("Clicks ").removesuffix("."))))
    return states


def main(cli, renderer, reference):
    root = Path("target/rust").resolve()
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="combo-toggle-", dir=root))
    print(out, flush=True)
    jobs, expected, commands = [], {}, []
    for action in ACTIONS:
        commands.extend([{"focus": "Before"} if action == "focus" else {"key": action},
                         {"advanceMs": 32}, {"tree": True}])
    for theme in ("light", "dark"):
        for scale in (1, 2):
            name = f"{theme}-{scale}"
            data = json.loads((reference / (name + ".json")).read_bytes())
            if (data["theme"], data["scale"], data["version"], data["browser"].split(".")[0],
                data["actions"], len(data["states"])) != (theme, scale, "9.75.0", "159", ACTIONS, len(ACTIONS)):
                raise ValueError(f"incompatible browser recording {name}")
            # Native trees expose focus traversal, not the numeric tabIndex.
            for state in data["states"]:
                if state.pop("order") != (-1 if state["arrowDisabled"] else 0):
                    raise ValueError("browser tab order changed")
            expected[name] = data["states"]
            scenario = out / (name + ".json")
            save(scenario, commands)
            jobs.append(dict(id=name, theme=theme, scale=scale, motion="reduce", scenario=str(scenario)))
    save(out / "jobs.json", jobs)
    run = subprocess.run([cli, "test", "-p", "rufluent-comboboxes", ENTRY, "--engine", "native",
                          "--ruvis-path", renderer, "--matrix", out / "jobs.json", "--json"], stdout=subprocess.PIPE)
    (out / "trace.json").write_bytes(run.stdout)
    run.check_returncode()
    report = dict(cli=hashlib.sha256(cli.read_bytes()).hexdigest(), reference=str(reference.resolve()),
                  cases={}, issues=[])
    for case, name in zip(json.loads(run.stdout)["cases"], expected, strict=True):
        if case["id"] != name or case["exitCode"]:
            raise ValueError(name)
        actual = decode(case["result"])
        report["cases"][name] = actual
        for i, (a, b) in enumerate(zip(actual, expected[name], strict=True)):
            for key in sorted(a.keys() | b.keys()):
                if a[key] != b[key]:
                    report["issues"].append([name, i, key, a[key], b[key]])
    save(out / "report.json", report)
    print(len(jobs), "profiles", len(commands) * len(jobs), "steps", len(report["issues"]), "differences")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main(*map(Path, sys.argv[1:])))
