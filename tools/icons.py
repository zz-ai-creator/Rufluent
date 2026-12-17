"""Compare projected icon slots and text order against the React button fixture."""
import json
from pathlib import Path
import preview
import sys

from PIL import Image, ImageChops
from evidence import digest

cli, ruvis = sys.argv[1:]
root = Path(".local/m10/icons")
entry = Path("examples/icons/App.ruvue")
scenario = entry.with_name("test.json")
sources = [entry,scenario,Path("tools/reference/icons.jsx"),Path("tools/reference/icons.cjs"),
           Path("tools/reference/package-lock.json"),Path("crates/rufluent/components/RButton.ruvue"),
           Path("crates/rufluent/components/RTheme.ruvue")]
report = {"sources":{p.as_posix():digest(p) for p in sources}, "results":{}}
errors = []


def edges(bounds):
    return (bounds["x"], bounds["y"], bounds["x"]+bounds["width"], bounds["y"]+bounds["height"])


def metrics(button, icon, text):
    ix,iy,ir,ib = edges(icon)
    tx,_,tr,_ = edges(text)
    before = ix < tx
    return dict(button=edges(button), icon=(ix,iy,ir,ib), gap=tx-ir if before else ix-tr,
                position="before" if before else "after")


for theme in ("light","dark"):
    for scale in (1,2):
        key = theme+str(scale)
        def run(action,*extra):
            cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",ruvis,
                   "--theme",theme,"--scale",str(scale),"--json",*extra]
            result = preview.run(cmd, capture_output=True, encoding="utf8",timeout=180)
            data = json.loads(result.stdout)
            if result.returncode or not data["ok"]:
                raise RuntimeError(data["diagnostics"])
            return data
        ref = json.loads((root/(key+".json")).read_text())
        if (ref["version"],ref["theme"],ref["scale"],len(ref["rows"]))!=("9.75.0",theme,scale,6):
            raise ValueError("Mismatched button reference")
        steps = run("test","--scenario",str(scenario))["steps"]
        if len(steps)!=12 or not all(step["ok"] for step in steps):
            raise ValueError("Missing activation evidence")
        nodes = run("tree")["elements"]
        path = root/(key+"-native.png")
        run("render","--output",str(path))
        a,b = [Image.open(p).convert("RGB") for p in (root/(key+"-react.png"),path)]
        if a.size != b.size or a.size != (220*scale,360*scale):
            raise ValueError("Mismatched viewport")
        diff = ImageChops.difference(a,b)
        diff.save(root/(key+"-diff.png"))
        rows = report["results"][key] = {}
        for expected in ref["rows"]:
            label = expected["label"]
            i, = [i for i,n in enumerate(nodes) if n["role"]=="Button" and n["label"]==label]
            button = nodes[i]["bounds"]
            children = []
            for n in nodes[i+1:]:
                if n["role"]:
                    break
                if n["text"] in ("+","Save"):
                    children.append(n["bounds"])
            icon,text = children
            native = metrics(button,icon,text)
            browser = metrics(expected["button"],expected["icon"],expected["text"])
            delta = max(abs(x-y) for k in ("button","icon") for x,y in zip(native[k],browser[k]))
            area = diff.crop(tuple(round(x*scale) for x in native["button"]))
            rows[label] = dict(native=native, browser=browser, maxEdgeError=delta,
                               changedPixels=sum(px!=(0,0,0) for px in (
                                   area.get_flattened_data() if hasattr(area,"get_flattened_data") else area.getdata())))
            if delta>1 or abs(native["gap"]-browser["gap"])>1 or native["position"]!=browser["position"]:
                errors.append((key,label))
report["failures"] = errors
Path("catalog/button-icons.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print("24 icon position comparisons. Outside tolerance:",errors)
sys.exit(int(bool(errors)))
