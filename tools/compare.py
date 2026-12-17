"""Compare like-for-like states. Pixel differences include text rasterization."""
from field_geometry import field_box
from regions import classify
from evidence import verify, digest, PAIRS, CONTROLS
import sys
import json
from pathlib import Path
from PIL import Image, ImageChops

scale = int(sys.argv[1]) if len(sys.argv)>1 else 1
if scale not in (1, 2):
    raise ValueError("Expected scale 1 or 2")
root = Path(".local/m10") / ("2x" if scale==2 else ".")
def read(file):
    return json.loads((root/file).read_text(encoding="utf8"))

inputs = {side: verify(root, scale, side) for side in ("react","native")}
report = dict(reference="9.75.0", sources=inputs, lock=digest(Path("tools/reference/package-lock.json")),
              gate=dict(edgeTolerance=1, solidColorTolerance=0, behavior="exact", issues=[]),
              viewport=[360,200], scale=scale, themes={})
for theme in ["light","dark"]:
    ref = read(theme+"-react.json")
    rest = Image.open(root/f"{theme}-react-rest.png").convert("RGB")
    for state in (*PAIRS,"changed"):
        hashes = ref["frames"][state]
        if hashes != [digest(root/f"{theme}-react-{state}.png")]*5:
            raise ValueError(f"Unstable React reference {theme} {state}")
    nodes = read(theme+"-tree-result.json")["elements"]
    trace = read(theme+"-trace.json")
    required = set(PAIRS) | {"changed"}
    if set(ref["states"]) != required or ref.get("scale",1) != scale:
        raise ValueError(f"Incomplete reference or wrong scale: {theme}")
    if set(trace) != {"tree","focus","button","input","select","disabled","selection","edit"} or any(trace.values()):
        raise SystemExit(f"Failed scenario: {trace}")
    data = report["themes"][theme] = dict(browser=ref["browser"], frames=ref["frames"], events=ref["events"],
        browserFonts=ref["fonts"], browserAccessibility=ref["accessibility"], locale=ref["locale"], direction=ref["direction"], platform=ref["platform"],
        scenarios=trace, boxes={}, states={}, regions={})
    if ref["events"] != ["save", ["change", "Ada"], ["change", "Manual"]]:
        raise ValueError(f"Unexpected React events in {theme}")
    for control, label in zip(ref["states"]["rest"], ["Save","Name","Mode"]):
        tag = control["tag"]
        index = next(i for i,n in enumerate(nodes) if n["role"] and n["label"] == label)
        node = nodes[index]
        # The editable text node sits inside the outlined field.
        box = field_box(nodes,index) if tag=="input" else node["bounds"]
        target = {k:control[k] for k in box}
        def edges(b):
            return b["x"], b["y"], b["x"]+b["width"], b["y"]+b["height"]
        delta = max(abs(x-y) for x,y in zip(edges(box),edges(target)))
        data["boxes"][tag] = dict(reference=target, native=box, edgeError=delta,
            nativeRole=node["role"], label=label, nativeValue=node["value"], referenceValue=control["value"])
    for state, controls in ref["states"].items():
        if tuple(item["tag"] for item in controls) != CONTROLS:
            raise ValueError(f"Incomplete controls in {theme} {state}")
        if state=="changed":
            continue
        a,b = [Image.open(root/f"{theme}-{side}-{state}.png").convert("RGB") for side in ("react","native")]
        if a.size != b.size or a.size != (360*scale,200*scale):
            raise ValueError(f"Bad {theme} {state} dimensions: {a.size}, {b.size}")
        diff = ImageChops.difference(a,b)
        diff.save(root/f"{theme}-diff-{state}.png")
        data["regions"][state] = classify(a,b,controls,scale,state,rest)
        metrics = data["states"][state] = {}
        for c in controls:
            x,y,w,h = [round(scale*c[k]) for k in ("x","y","width","height")]
            area = diff.crop((x,y,x+w,y+h))
            metrics[c["tag"]] = dict(changedPixels=sum(pixel!=(0,0,0) for pixel in (area.get_flattened_data() if hasattr(area, "get_flattened_data") else area.getdata())),
                fill=[im.getpixel((x+5*scale,y+5*scale)) for im in (a,b)],
                top=[im.getpixel((x+w//2,y)) for im in (a,b)],
                bottom=[im.getpixel((x+w//2,y+h-1)) for im in (a,b)])
    print(theme, len(data["states"]), [m["changedPixels"] for m in data["states"]["rest"].values()])
gate = report["gate"]
for theme, evidence in report["themes"].items():
    for tag,box in evidence["boxes"].items():
        ax = evidence["browserAccessibility"][tag]
        role = {"Button":"button","Select":"combobox","TextInput":"textbox"}.get(box["nativeRole"])
        if box["edgeError"]>gate["edgeTolerance"]:
            gate["issues"].append(f"{theme} {tag} geometry")
        if role!=ax["role"] or box["label"]!=ax["name"] or box["nativeValue"]!=ax.get("value"):
            gate["issues"].append(f"{theme} {tag} semantics")
    for state,tags in evidence["states"].items():
        for tag,metrics in tags.items():
            for part in ("fill","top","bottom"):
                a,b = metrics[part]
                if a!=b:
                    gate["issues"].append(f"{theme} {state} {tag} {part}")
        region = evidence["regions"][state]
        if any(a!=b for a,b in region.get("focusWidth",[])):
            gate["issues"].append(f"{theme} {state} focus width")
        if len(set(region.get("selectionBackground",[])))>1:
            gate["issues"].append(f"{theme} {state} selection background")
        if region.get("straightEdgeMismatch"):
            gate["issues"].append(f"{theme} {state} straight edges")
        if region["counts"].get("outside"):
            gate["issues"].append(f"{theme} {state} outside control")
gate["status"] = "open" if gate["issues"] else "passed"
gate["scope"] = "Geometry, semantics, edge and fill samples, focus thickness and selection background"
report["analysis"] = {str(p.as_posix()):digest(p) for p in map(Path,("tools/compare.py","tools/regions.py","tools/field_geometry.py"))}
Path("catalog/pilot-2x.json" if scale==2 else "catalog/pilot.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
