"""Check projected ownership, nested provider identity and native radio key routing."""
import json
from pathlib import Path
import sys
from evidence import digest
import preview

cli,renderer = sys.argv[1:]
base = Path("examples/probes")
fixtures = {"context/App":["context/test"],"RadioHome":["RadioHome","RadioEnd"]}
files = [Path("tools/context.py"),Path("tools/preview.py"),*sorted((base/"context").glob("*.ruvue")),
         base/"RadioHome.ruvue",*[base/(test+".json") for tests in fixtures.values() for test in tests]]
report = dict(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},cases={})
for entry,tests in fixtures.items():
    for engine in ("quickjs","v8"):
        for scale in (1,2):
            for test in tests:
                scenario = base/(test+".json")
                cmd = [cli,"test",str(base/(entry+".ruvue")),"--backend","ruvis","--ruvis-path",renderer,
                       "--engine",engine,"--scale",str(scale),"--scenario",str(scenario),"--json"]
                result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
                data = json.loads(result.stdout)
                if result.returncode or not data["ok"] or data["engine"]!=engine:
                    raise RuntimeError(data["diagnostics"])
                steps = json.loads(scenario.read_text())
                if [s["action"] for s in data["steps"] if s["ok"]]!=[next(iter(s)) for s in steps]:
                    raise ValueError("Incomplete replay")
                changes = [e["args"] for e in data["events"] if e["name"]=="change"]
                if changes!=([["a"],["b"]] if entry=="context/App" else []):
                    raise ValueError(data["events"])
                report["cases"][f"{test}-{engine}-{scale}"] = dict(steps=len(steps),events=data["events"])
                print(test,engine,scale,len(steps))
Path("catalog/context.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
