"""Compare CSS weight selection with identical text and no library components."""
from pathlib import Path
import json
import sys

from evidence import digest
import preview

cli, renderer = sys.argv[1:]
root = Path(".local/m10/font-weight")
entry = Path("examples/probes/FontWeight.ruvue")
reference = Path("catalog/font-weight-browser.json")
web = json.loads(reference.read_bytes())
files = [entry, reference, Path("tools/reference/font-weight.cjs"), Path("tools/reference/stable.cjs"),
         Path("tools/preview.py"), Path("tools/font_weight.py")]
report = dict(sources={p.as_posix():digest(p) for p in files}, cli=digest(Path(cli)), cases={}, issues=[])
for engine in ("quickjs", "v8"):
    for ratio in ("1", "2"):
        ref = web["cases"][ratio]
        assert ref["hashes"] == [digest(root / (ratio + ".png"))] * 5
        assert [r["weight"] for r in ref["rows"]] == [400,500,600,700]
        cmd = [cli, "tree", str(entry), "--backend", "ruvis", "--ruvis-path", renderer,
               "--engine", engine, "--scale", ratio, "--json"]
        result = preview.run(cmd, capture_output=True, encoding="utf8", timeout=150, check=True)
        data = json.loads(result.stdout)
        assert data["ok"] and data["engine"] == engine
        nodes = [n for n in data["elements"] if n["text"] == "medium"]
        name = engine+"-"+ratio
        rows = report["cases"][name] = []
        for node, target in zip(nodes, ref["rows"], strict=True):
            logical = node["layoutBounds"]
            delta = {k:logical[k] - target[k] for k in ("width","height","y")}
            rows.append(dict(weight=target["weight"], web=target, layout=logical,
                             paint=node["bounds"], delta=delta))
            if any(delta.values()):
                report["issues"].append([name,target["weight"],delta])
        print(name, [(r["weight"],r["web"]["width"],r["layout"]["width"]) for r in rows])
Path("catalog/font-weight-native.json").write_bytes((json.dumps(report, indent=2)+"\n").encode())
sys.exit(int(bool(report["issues"])))
