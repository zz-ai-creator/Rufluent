"""Compare pilot dimensions and RGB crops across intrinsic and constrained layouts."""
import json
from pathlib import Path
import preview
import sys

from PIL import Image, ImageChops
from evidence import digest
from field_geometry import field_box

cli, ruvis = sys.argv[1:3]
root = Path(".local/m10/variants")
fields = "--fields" in sys.argv
source = Path("examples/sizes") / ("Fields.ruvue" if fields else "App.ruvue")
ref = Path("catalog/react-variants.json")
fixtures = json.loads(ref.read_text(encoding="utf8"))
for name, expected in fixtures["sources"].items():
    if digest(Path("tools/reference") / name) != expected:
        raise ValueError(f"Stale React fixture: {name}")
cases = {"Small":"smallPlain", "Medium":"mediumPlain", "Large":"largePlain", "Long":"constrained"}
if fields:
    cases = {"Small":"smallPlain", "Medium":"mediumPlain", "Large":"largePlain", "Error":"invalid"}
report = {"reference":digest(ref), "results":{}, "sources":{str(p.as_posix()):digest(p)
          for p in (source, Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*sorted(Path("crates/rufluent/components").glob("*.ruvue")))}}
errors = []
for theme in ("light", "dark"):
    for scale in (1,2):
        prefix = f"{theme}-{scale}"
        def run(action, *args):
            command = [cli, action, str(source), "--backend", "ruvis", "--ruvis-path", ruvis,
                       "--theme",theme,"--scale",str(scale),"--json", *args]
            result = preview.run(command, capture_output=True, encoding="utf8",timeout=180)
            data = json.loads(result.stdout)
            if result.returncode or not data["ok"]:
                raise RuntimeError(data["diagnostics"])
            return data
        nodes = run("tree")["elements"]
        image = root / f"{prefix}-{source.stem}-sizes.png"
        run("render","--output",str(image))
        native = Image.open(image).convert("RGB")
        pairs = []
        if fields:
            for tag, title in [(1,"Name"),(2,"Mode")]:
                indices = [next(i for i,n in enumerate(nodes) if n["role"] and n["label"]==f"{size} {title}")
                           for size in ("Small","Medium","Large","Invalid")]
                for name,index in zip(cases.values(),indices,strict=True):
                    bounds = field_box(nodes,index) if tag==1 else nodes[index]["bounds"]
                    pairs.append((tag,name,bounds))
        else:
            for label,name in cases.items():
                bounds = next(n["bounds"] for n in nodes if n["role"]=="Button" and n["label"]==label)
                pairs.append((0,name,bounds))
        for tag,name,actual in pairs:
            key = f"{prefix}-{name}"
            reference = fixtures["results"][key]
            expected = reference["geometry"][tag]
            case = key+"-"+expected["tag"]
            dimensions = ["width","height"]
            delta = max(abs(expected[k]-actual[k]) for k in dimensions)
            if delta > 1:
                errors.append(case)
            result = report["results"][case] = dict(expected=[expected[k] for k in dimensions],
                actual=[actual[k] for k in dimensions], maxError=delta)
            path = root / (key + ".png")
            if digest(path) != reference["image"]:
                raise ValueError(f"Stale reference: {path}")
            def crop(im, bounds):
                x,y,w,h = (round(bounds[k]*scale) for k in ("x","y","width","height"))
                return im.crop((x,y,x+w,y+h))
            a,b = crop(Image.open(path).convert("RGB"),expected), crop(native,actual)
            if a.size == b.size:
                diff = ImageChops.difference(a,b)
                diff.save(root / f"{case}-diff.png")
                result["changedPixels"] = sum(
                    pixel != (0,0,0) for pixel in (diff.get_flattened_data() if hasattr(diff,"get_flattened_data") else diff.getdata()))
Path("catalog/field-sizes.json" if fields else "catalog/button-sizes.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(len(report["results"]), "dimension comparisons. Outside 1px:", errors)
sys.exit(int(bool(errors)))
