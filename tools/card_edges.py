"""Compare nested previews and wrapping headers against stable browser frames."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops
from evidence import digest
from card_contract import edges
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/card-edges")
entry = Path("examples/cards/Edges.ruvue")
ref = Path("target/card-edges-react.json")
web = json.loads(ref.read_bytes())
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
components = Path("crates/rufluent/components")
sources = [entry, ref, Path("tools/card_contract.py"), Path("tools/card_edges.py"), Path("tools/preview.py"),
           components/"RTheme.ruvue", components/"RButton.ruvue",
           *sorted((components/"cards").glob("RCard*.ruvue")),
           *[Path("tools/reference")/p for p in ("card-edges.jsx","card-edges.cjs","stable.cjs","package-lock.json")]]
report = dict(engine=engine, cliSha256=digest(Path(cli)), sources={p.as_posix():digest(p) for p in sources},
              version=web["version"], cases={}, issues=[])


for key, case in web["cases"].items():
    theme, ratio = key.split("-")
    scale = int(ratio)
    original = root/(key+".png")
    assert case["hashes"] == [digest(original)]*5
    native = root/(key+"-"+engine+".png")
    native.unlink(missing_ok=True)
    scenario = native.with_suffix(".json")
    steps = [{"screenshot":native.as_posix()}]
    scenario.write_bytes(json.dumps(steps).encode())
    def run(action, *extra):
        cmd = [cli, action, str(entry), "--backend", "ruvis", "--ruvis-path", renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*extra]
        result = preview.run(cmd, capture_output=True, encoding="utf8", timeout=150)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"] != engine:
            raise RuntimeError(data["diagnostics"])
        return data
    data = run("test","--scenario",str(scenario))
    assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
    nodes = run("tree")["elements"]
    boxes = {}
    assert len(case["boxes"]) == 19
    for name, expected in case["boxes"].items():
        item, = [n for n in nodes if n.get("elementId")==name]
        actual = boxes[name] = item["layoutBounds"]
        if max(abs(a-b) for a,b in zip(edges(actual),edges(expected))) > 1:
            report["issues"].append([key,name,actual,expected])
    a,b = [Image.open(path).convert("RGB") for path in (original,native)]
    assert a.size == b.size == (320*scale,840*scale)
    diff = ImageChops.difference(a,b)
    pixels = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
    report["cases"][key] = dict(boxes=boxes,image=digest(native),changedPixels=pixels)
    if pixels:
        report["issues"].append([key,"pixels",pixels])
Path(f"target/card-edges-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:5])
sys.exit(int(bool(report["issues"])))
