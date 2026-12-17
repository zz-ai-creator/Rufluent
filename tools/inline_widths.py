"""Measure intrinsic advances independently of snapped paint coordinates."""
import json
from pathlib import Path
import sys
from evidence import digest
import preview

cli,renderer = sys.argv[1:]
entry = Path("examples/probes/InlineWidths.ruvue")
root = Path(".local/m10/inline-widths")
report = json.loads((root/"reference.json").read_text())
files = [entry,Path("tools/reference/inline-widths.cjs"),Path("tools/reference/stable.cjs"),
         Path("tools/inline_widths.py"),Path("tools/preview.py")]
report.update(cliSha256=digest(Path(cli)),sources={p.as_posix():digest(p) for p in files},issues=[])
if set(report["cases"])!={"1","2"}:
    raise ValueError("Incomplete scale matrix")
for ratio,rows in report["cases"].items():
    if len(rows)!=4 or report["frames"][ratio]!=[digest(root/f"row-{ratio}.png")]*5:
        raise ValueError("Incomplete or unstable reference")
    for engine in ("quickjs","v8"):
        cmd = [cli,"tree",str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--engine",engine,"--scale",ratio,"--json"]
        result = preview.run(cmd,check=True,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if not data["ok"] or data["engine"]!=engine:
            raise ValueError(data["diagnostics"])
        nodes = [n for n in data["elements"] if n["text"]]
        for node,row in zip(nodes,rows,strict=True):
            if node["text"]!=row["text"]:
                raise ValueError("Text mismatch")
            box = node["layoutBounds"]
            delta = [box[k]-row[k] for k in ("x","width")]
            delta.append(box["x"]+box["width"]-row["x"]-row["width"])
            row[engine] = dict(layout=box,paint=node["bounds"],delta=delta)
            if any(delta):
                report["issues"].append([ratio,engine,row["text"],delta])
        print(ratio,engine,[r[engine]["delta"] for r in rows])
Path("catalog/inline-widths.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
sys.exit(int(bool(report["issues"])))
