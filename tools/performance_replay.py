"""Measure whole CLI transactions, including compilation and offscreen rendering."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter_ns

from performance_fixtures import generate, ROOT, sha

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cli", type=Path)
parser.add_argument("--engine", choices=["quickjs", "v8"], required=True)
parser.add_argument("--ruvis-path", type=Path, required=True)
args = parser.parse_args()
source = generate(check=True)["sources"]
folder = ROOT / ("timing-" + args.engine)
folder.mkdir(parents=True, exist_ok=True)
manifest = ROOT / "app/Cargo.toml"
steps = [{"assertVisible":"Row 001"}]
wheel = [32]*82+[8]
for delta in wheel+[-d for d in reversed(wheel)]:
    steps.append({"wheel":{"at":[400,300],"deltaY":delta}})
steps.extend([{"focus":"Search"}]+[{"type":"a"}]*100+[{"assertSemantics":{"label":"Search","value":"a"*100}}])
labels = ["Row 001","Item 001"]*50
steps.extend({"click":name} for name in labels)
steps.extend([{"wheel":{"at":[400,300],"deltaY":2632}},{"click":"Row 100"},{"assertVisible":"Item 100"}])
records = []
for name, actions in (("first",steps[:1]), ("repeat",steps[:1]), ("full",steps)):
    image = folder/(name+".png")
    image.unlink(missing_ok=True)
    scenario = folder/(name+"-steps.json")
    sequence = actions+[{"screenshot":image.as_posix()}]
    scenario.write_bytes(json.dumps(sequence).encode())
    start = perf_counter_ns()
    result = subprocess.run([args.cli,"test","--manifest-path",manifest,"--engine",args.engine,
            "--ruvis-path",args.ruvis_path,"--theme","light","--scenario",scenario,"--json"],
            capture_output=True,timeout=240)
    elapsed = (perf_counter_ns()-start)/1e6
    (folder/(name+".json")).write_bytes(result.stdout)
    data = json.loads(result.stdout)
    if (result.returncode or not data["ok"] or data["diagnostics"] or data["engine"]!=args.engine
            or len(data["steps"])!=len(sequence) or not all(s["ok"] for s in data["steps"])):
        raise ValueError((name,data["diagnostics"][:3]))
    if name=="full":
        presses = [e["args"] for e in data["events"] if e["name"]=="pressed"]
        edits = [e["args"] for e in data["events"] if e["name"]=="update:modelValue"]
        if presses!=[[s] for s in labels+["Row 100"]] or edits!=[["a"*i] for i in range(1,101)]:
            raise ValueError((len(presses),len(edits)))
    records.append(dict(case=name,elapsedMs=elapsed,hostCached=data["cached"],
                        steps=len(sequence),events=len(data["events"]),png=sha(image.read_bytes())))
    print(args.engine,name,elapsed,data["cached"],len(sequence),flush=True)
if records[0]["png"]!=records[1]["png"]:
    raise ValueError("First and repeat captures differ")
(folder/"report.json").write_bytes(json.dumps(dict(sources=source,cli=sha(args.cli.read_bytes()),
    engine=args.engine,records=records),indent=2).encode())
