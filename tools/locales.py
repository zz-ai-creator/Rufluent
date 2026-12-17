"""Compare language inheritance, box edges and the side of the input text."""
import json
import preview
import sys
from pathlib import Path

from PIL import Image, ImageChops
from evidence import digest
from field_geometry import field_box

cli, ruvis = sys.argv[1:]
ref = Path("catalog/react-variants.json")
fixtures = json.loads(ref.read_text(encoding="utf8"))
root = Path(".local/m10/variants")
sources = [ref, *Path("examples/locales").glob("*.ruvue"),
           Path("tools/preview.py"),Path("crates/rufluent/icons/RChevronDown.ruvue"),*Path("crates/rufluent/components").glob("*.ruvue")]
report = {"sources":{p.as_posix():digest(p) for p in sorted(sources)}, "results":{}}
errors = []


def text_side(image, bounds, scale):
    # Omit the border and rounded corners. Keep low-contrast editor glyphs.
    x,y,w,h = [round(bounds[k]*scale) for k in ("x","y","width","height")]
    region = image.crop((x+4*scale,y+3*scale,x+w-4*scale,y+h-3*scale))
    bg = Image.new("RGB",region.size,region.getpixel((region.width//2,region.height//2)))
    ink = ImageChops.difference(region,bg).getbbox()
    if not ink:
        return "missing"
    return "left" if ink[0]+ink[2] < region.width else "right"


for case in ("cjk","rtl"):
    entry = Path("examples/locales")/(case.upper()+".ruvue")
    fixture = fixtures["fixtures"][case]
    for theme in ("light","dark"):
        for scale in (1,2):
            key = f"{theme}-{scale}-{case}"
            actual = root/(key+"-native.png")
            expected = root/(key+".png")
            reference = fixtures["results"][key]
            if digest(expected) != reference["image"]:
                raise ValueError(key+" stale reference")
            def run(action,*args):
                cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                       "--theme",theme,"--scale",str(scale),"--json",*args]
                proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=180)
                result = json.loads(proc.stdout)
                if proc.returncode or not result["ok"]:
                    raise RuntimeError(result["diagnostics"])
                return result
            nodes = run("tree")["elements"]
            run("render","--output",str(actual))
            a,b = [Image.open(p).convert("RGB") for p in (expected,actual)]
            if a.size != b.size or a.size != (360*scale,240*scale):
                raise ValueError("Mismatched viewport")
            diff = ImageChops.difference(a,b)
            diff.save(root/(key+"-diff.png"))
            row = report["results"][key] = {}
            for c,label in zip(reference["geometry"],[fixture["label"],"Name","Mode"],strict=True):
                i, = [i for i,n in enumerate(nodes) if n["role"] and n["label"]==label]
                node = nodes[i]
                tag = c["tag"]
                bounds = field_box(nodes,i) if tag=="input" else node["bounds"]
                def edges(r):
                    return r["x"],r["y"],r["x"]+r["width"],r["y"]+r["height"]
                delta = max(abs(x-y) for x,y in zip(edges(bounds),edges(c)))
                item = row[tag] = dict(maxEdgeError=delta,lang=node["lang"],role=node["role"],
                                       native=bounds,expected={k:c[k] for k in bounds})
                if delta>1 or node["lang"]!=fixture["language"]:
                    errors.append((key,tag,"geometry or language"))
                if tag=="input":
                    item["textSide"] = [text_side(a,c,scale),text_side(b,bounds,scale)]
                    if item["textSide"][0]!=item["textSide"][1] or "missing" in item["textSide"] or node["value"]!=c["value"]:
                        errors.append((key,tag,"text"))
                if tag=="select" and not any(n["text"]==c["value"] for n in nodes):
                    errors.append((key,tag,"value"))
report["failures"] = errors
Path("catalog/locales.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print("Outside tolerance:",errors)
sys.exit(int(bool(errors)))
