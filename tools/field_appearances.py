"""Compare resting field surfaces on a contrasting canvas."""
import json
from pathlib import Path
import preview
import sys

from PIL import Image, ImageChops
from evidence import digest
from field_geometry import field_box

cli, ruvis = sys.argv[1:3]
engine = sys.argv[3] if len(sys.argv) == 4 else "quickjs"
assert engine in ("quickjs", "v8")
entry = Path("examples/appearances/Fields.ruvue")
root = Path("target/field-appearances")
out = root / engine
out.mkdir(parents=True, exist_ok=True)
sources = [entry, Path("tools/reference/fields.jsx"), Path("tools/reference/fields.cjs"),
           Path("tools/reference/package-lock.json"), Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = {"engine": engine, "cli": digest(Path(cli)), "sources": {p.as_posix(): digest(p) for p in sorted(sources)}, "cases": {}}
failures = []
def measure_text(image,x,y,w,h,scale):
    # The first quarter contains only Alex or Auto. Exclude the field stroke and chevron.
    patch = image.crop((x+4*scale,y+3*scale,x+w//4,y+h-3*scale))
    bg = image.getpixel((x+w//2,y+h//2))
    def luma(rgb):
        return sum(c*k for c,k in zip(rgb,(0.2126,0.7152,0.0722)))
    reference = luma(bg)
    foreground = max((rgb for _,rgb in patch.getcolors(patch.width*patch.height)),
                     key=lambda rgb: abs(luma(rgb)-reference))
    return dict(background=bg, extremum=foreground, lumaDelta=round(luma(foreground)-reference,2))
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}{scale}"
        ref = json.loads((root / f"{key}.json").read_text())
        if (ref["version"],ref["theme"],ref["scale"]) != ("9.75.0", theme, scale):
            raise ValueError("Mismatched reference")
        if len(ref["hashes"]) != 5 or set(ref["hashes"]) != {digest(root / f"{key}-react.png")}:
            raise ValueError("Unstable or stale field reference")
        def run(action, *args):
            cmd = [cli, action, str(entry), "--backend", "ruvis", "--ruvis-path", ruvis,
                   "--engine", engine, "--theme", theme, "--scale", str(scale), "--json", *args]
            proc = preview.run(cmd, capture_output=True, encoding="utf8", timeout=160)
            result = json.loads(proc.stdout)
            if proc.returncode or not result["ok"] or result["engine"] != engine:
                raise RuntimeError(result["diagnostics"])
            return result
        nodes = run("tree")["elements"]
        native = out / f"{key}-native.png"
        run("render", "--output", str(native))
        images = [Image.open(file).convert("RGB") for file in (root / f"{key}-react.png",native)]
        if any(im.size != (360*scale,400*scale) for im in images):
            raise ValueError("Unexpected viewport")
        diff = ImageChops.difference(*images)
        diff.save(out / f"{key}-diff.png")
        cases = report["cases"][key] = {}
        for box in ref["boxes"]:
            label = box["label"]
            index, = [i for i,n in enumerate(nodes) if n["role"] and n["label"] == label]
            actual = field_box(nodes,index) if label.endswith(" input") else nodes[index]["bounds"]
            delta = max(abs(actual[k]-box[k]) for k in ("x","y","width","height"))
            x,y,w,h = (round(box[k]*scale) for k in ("x","y","width","height"))
            crop = diff.crop((x,y,x+w,y+h))
            samples = {part:[im.getpixel(point) for im in images] for part,point in
                       (("fill",(x+w//2,y+h//2)), ("top",(x+w//2,y)),
                        ("bottom",(x+w//2,y+h-1)), ("left",(x,y+h//2)))}
            text = [measure_text(im,x,y,w,h,scale) for im in images]
            cases[label] = {"textSamples":text, "maxError":delta, "samples":samples, "changedPixels":sum(
                p != (0,0,0) for p in (crop.get_flattened_data() if hasattr(crop,"get_flattened_data") else crop.getdata()))}
            if delta > 1 or any(a != b for a,b in samples.values()):
                failures.append((key,label))
        if len(cases) != 8:
            raise ValueError("Missing field appearances")
(out / "report.json").write_text(json.dumps(report, indent=2)+"\n", newline="\n")
print("32 surface comparisons. Outside tolerance:", failures)
print("Text samples with opposite luminance direction:", sum(
    a["lumaDelta"]*b["lumaDelta"] <= 0 for group in report["cases"].values()
    for record in group.values() for a,b in [record["textSamples"]]))
sys.exit(int(bool(failures)))
