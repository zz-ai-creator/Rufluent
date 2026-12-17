"""Run component contract tests serially. Preserve failures as failed checks."""
import json
from pathlib import Path
import preview
import sys

from evidence import digest

cli, ruvis = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv) > 3 else "quickjs"
if engine not in ("quickjs", "v8"):
    raise ValueError("Expected quickjs or v8")
cases = ("button/test", "fields/test", "instances/test", "model/test",
         "updates/test", "fields/updates")
updates = {
    "updates/test": [("update:modelValue", ["Alexa"]), ("update:modelValue", ["Alexab"])],
    "fields/updates": [("update:modelValue", ["Alexa"]),
                       ("update:modelValue", ["Manual"]), ("change", ["Manual"]),
                       ("update:modelValue", ["Auto"]), ("change", ["Auto"])],
}
report = {"cliSha256":digest(Path(cli)), "engine":engine, "cases":{}, "sources":{}}
files = {Path("tools/contracts.py"),Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue")} | set(Path("crates/rufluent/components").glob("*.ruvue"))
for case in cases:
    scenario = Path("examples") / (case + ".json")
    files.add(scenario)
    files.update(scenario.parent.glob("*.ruvue"))
report["sources"] = {p.as_posix():digest(p) for p in sorted(files)}
for case in cases:
    scenario = Path("examples") / (case + ".json")
    expected = json.loads(scenario.read_text(encoding="utf8"))
    command = [cli, "test", str(scenario.parent/"App.ruvue"), "--backend", "ruvis",
               "--ruvis-path", ruvis, "--engine", engine, "--scenario", str(scenario), "--json"]
    proc = preview.run(command, capture_output=True, encoding="utf8", timeout=200)
    result = json.loads(proc.stdout)
    failure = None
    if proc.returncode or not result["ok"]:
        failure = result["diagnostics"][0]["message"]
        if not failure.startswith("Step "):
            raise RuntimeError(failure)
    elif result["engine"] != engine or len(result["steps"]) != len(expected) or not all(
        step["ok"] and step["action"] == next(iter(source))
        for source, step in zip(expected, result["steps"], strict=True)
    ):
        raise ValueError(f"Incomplete replay of {case}")
    events = result.get("events")
    if case in updates and not failure:
        if (not isinstance(events,list) or [(e["name"],e["args"]) for e in events] != updates[case]
                or any(e["sequence"] != i for i,e in enumerate(events,1))):
            failure = "Unexpected model update order, payload, or count"
    report["cases"][case] = {"emissions":events,"assertions":sum(next(iter(s)).startswith("assert") for s in expected),
                             "steps":len(expected), "firstFailure":failure}
    print(case, failure or "passed")
if any(digest(Path(name))!=value for name,value in report["sources"].items()):
    raise SystemExit("Contract sources changed during replay")
Path(f"catalog/contracts-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(any(case["firstFailure"] for case in report["cases"].values())))
