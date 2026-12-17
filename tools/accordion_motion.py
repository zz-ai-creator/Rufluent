"""Measure disclosure height at fixed elapsed times, including intermediate frames."""
from pathlib import Path
import json
import sys
import preview
from evidence import digest

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/accordion/App.ruvue")
reference = Path("catalog/accordion-motion.json")
ref = json.loads(reference.read_text())
root = Path(".local/m10/accordion")
files = [entry,entry.with_name("Sections.ruvue"),reference,Path("tools/accordion_motion.py"),
         Path("tools/preview.py"),Path("crates/rufluent/components/RTheme.ruvue"),
         *sorted(Path("crates/rufluent/components/disclosure").glob("RAccordion*.ruvue")),
         *[Path("tools/reference")/p for p in ("accordion.jsx","accordion-motion.cjs","stable.cjs","package-lock.json")]]
report = dict(version=ref["version"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
for theme in ("light","dark"):
    for scale in (1,2):
        key = f"{theme}-{scale}"
        steps = []
        for label in ("Advanced","Account","Display"):
            steps.extend([{"click":label},{"advanceMs":200}])
        for trace in ref["samples"]:
            steps.append({"click":"Display"})
            previous = 0
            for sample in trace:
                steps.extend([{"advanceMs":sample["time"]-previous},{"inspect":"Display"},{"inspect":"Offline"}])
                previous = sample["time"]
        scenario = root/f"motion-{key}-{engine}.json"
        scenario.write_text(json.dumps(steps))
        cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--theme",theme,
               "--scale",str(scale),"--engine",engine,"--scenario",str(scenario),"--json"]
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"] or data["engine"]!=engine or len(data["steps"])!=len(steps):
            raise RuntimeError(data["diagnostics"])
        boxes = iter([s["bounds"] for s in data["steps"] if s["action"]=="inspect"])
        result = report["cases"][key] = []
        for phase,trace in zip(("close","open"),ref["samples"],strict=True):
            for sample in trace:
                trigger,sibling = next(boxes),next(boxes)
                height = sibling["y"]-trigger["y"]-trigger["height"]
                result.append(dict(phase=phase,reference=sample,height=height))
                if abs(height-sample["height"])>1:
                    report["issues"].append([key,phase,sample["time"],sample["height"],height])
        print(key,[s["height"] for s in result])
Path(f"catalog/accordion-motion-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(report["issues"])))
