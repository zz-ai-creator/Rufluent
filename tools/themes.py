"""Compare theme scopes with the pinned React providers."""
import json
from pathlib import Path
import preview
import sys

from PIL import Image, ImageChops
from evidence import digest
from field_geometry import field_box

cli, ruvis = sys.argv[1:]
entry = Path("examples/themes/App.ruvue")
root = Path(".local/m10/themes")
sources = [Path(__file__).resolve().relative_to(Path.cwd()), entry, entry.with_name("Sample.ruvue"), Path("catalog/themes.json"),
           *Path("crates/rufluent/themes").glob("*"), Path("tools/reference/themes.jsx"), Path("tools/reference/themes.cjs"),
           Path("tools/reference/package-lock.json"), Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = {"sources": {p.as_posix(): digest(p) for p in sorted(sources)}, "cases": {}}
failures = []
for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}{scale}"
        ref = json.loads((root / f"{key}.json").read_text())
        if (ref["version"],ref["theme"],ref["scale"]) != ("9.75.0", theme, scale):
            raise ValueError("Mismatched reference")
        def run(action, *args):
            cmd = [cli, action, str(entry), "--backend", "ruvis", "--ruvis-path", ruvis,
                   "--theme", theme, "--scale", str(scale), "--json", *args]
            proc = preview.run(cmd, capture_output=True, encoding="utf8", timeout=160)
            result = json.loads(proc.stdout)
            if proc.returncode or not result["ok"]:
                raise RuntimeError(result["diagnostics"])
            return result
        nodes = run("tree")["elements"]
        native = root / f"{key}-native.png"
        run("render", "--output", str(native))
        images = [Image.open(file).convert("RGB") for file in (root / f"{key}-react.png",native)]
        if any(im.size != (360*scale,448*scale) for im in images):
            raise ValueError("Unexpected viewport")
        diff = ImageChops.difference(*images)
        diff.save(root / f"{key}-diff.png")
        cases = report["cases"][key] = {}
        for box in ref["boxes"]:
            label = box["label"]
            index, = [i for i,n in enumerate(nodes) if n["role"] and n["label"] == label]
            actual = field_box(nodes,index) if label.endswith(" name") else nodes[index]["bounds"]
            delta = max(abs(actual[k]-box[k]) for k in ("x","y","width","height"))
            x,y,w,h = (round(box[k]*scale) for k in ("x","y","width","height"))
            crop = diff.crop((x,y,x+w,y+h))
            points = {"canvas": (4*scale,y+h//2), "fill": (x+8*scale,y+5*scale),
                      "bottom": (x+w//2,y+h-1)}
            samples = {part:[im.getpixel(point) for im in images] for part,point in points.items()}
            def contrast(image):
                def luminance(rgb):
                    channels = [v/255 for v in rgb]
                    return sum(w*(c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4)
                               for w,c in zip((0.2126,0.7152,0.0722),channels))
                bg = luminance(image.getpixel(points["fill"])) + 0.05
                inner = image.crop((x+6*scale,y+4*scale,x+w-6*scale,y+h-4*scale))
                values = (luminance(rgb)+0.05 for _,rgb in inner.getcolors(inner.width*inner.height))
                return round(max(max(v/bg,bg/v) for v in values),3)
            cases[label] = {"peakContrast":[contrast(image) for image in images], "maxError":delta, "samples":samples, "changedPixels":sum(
                p != (0,0,0) for p in (crop.get_flattened_data() if hasattr(crop,"get_flattened_data") else crop.getdata()))}
            if delta > 1 or any(a != b for a,b in samples.values()):
                failures.append((key,label))
        if len(cases) != 8:
            raise ValueError("Missing theme samples")
Path("catalog/theme-pilots.json").write_text(json.dumps(report, indent=2)+"\n", newline="\n")
print("32 surface comparisons. Outside tolerance:", failures)
sys.exit(int(bool(failures)))
