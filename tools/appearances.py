"""Compare the standalone appearance fixture to real browser states at 1x."""
import json
from pathlib import Path
import preview
import sys
from PIL import Image, ImageChops
from evidence import digest

cli, ruvis = sys.argv[1:]
out = Path(".local/m10/appearances")
entry = Path("examples/appearances/App.ruvue")
labels = ["Primary","Secondary","Outline","Subtle","Transparent","Square","Circular","Disabled"]
report = {"themes":{}, "sources":{p.as_posix():digest(p) for p in [
    entry,Path("crates/rufluent/components/RButton.ruvue"),Path("crates/rufluent/components/RTheme.ruvue"),
    Path("tools/reference/appearances.jsx"), Path("tools/reference/appearances.cjs"),Path("tools/reference/package-lock.json")]}}
errors = []
for theme in ("light","dark"):
    ref = json.loads((out/f"{theme}.json").read_text())
    if ref["version"]!="9.75.0":
        raise ValueError("Unexpected reference")
    def run(action,*extra):
        command=[cli,action,str(entry),"--backend","ruvis","--ruvis-path",ruvis,"--theme",theme,"--json",*extra]
        result=preview.run(command,capture_output=True,encoding="utf8",timeout=200)
        data=json.loads(result.stdout)
        if result.returncode or not data["ok"]:
            raise RuntimeError(data["diagnostics"])
        return data
    def shot(key):
        path=out/f"{theme}-native-{key}.png"
        path.unlink(missing_ok=True)
        return {"screenshot":path.as_posix()}
    steps=[shot("rest"),{"assertDisabled":"Disabled"}]
    for i,label in enumerate(labels[:5]):
        steps.extend([{"hover":label},shot(f"hover{i}")])
    scenario=out/f"{theme}-scenario.json"
    scenario.write_text(json.dumps(steps))
    run("test","--scenario",str(scenario))
    nodes=run("tree")["elements"]
    boxes={n["label"]:n["bounds"] for n in nodes if n["role"]=="Button"}
    data=report["themes"][theme]={}
    for key,controls in ref["states"].items():
        images=[Image.open(out/f"{theme}-{side}-{key}.png").convert("RGB") for side in ("react","native")]
        diff=ImageChops.difference(*images)
        diff.save(out/f"{theme}-diff-{key}.png")
        for i in range(8) if key=="rest" else [int(key[-1])]:
            name=labels[i]
            box=controls[i]
            x,y,w,h=[int(box[k]) for k in ("x","y","width","height")]
            area=diff.crop((x,y,x+w,y+h))
            delta=max(abs(box[k]-v) for k,v in boxes[name].items())
            samples={part:[im.getpixel(point) for im in images] for part,point in
                     (("fill",(x+8,y+8)),("border",(x+w//2,y)),("corner",(x,y)))}
            data[name+"-"+key]=dict(maxError=delta,samples=samples,changedPixels=sum(
                px!=(0,0,0) for px in (area.get_flattened_data() if hasattr(area,"get_flattened_data") else area.getdata())))
            if delta>1 or any(a!=b for a,b in samples.values()):
                errors.append((theme,name,key))
Path("catalog/button-appearances.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print("Outside geometry or color tolerances:",errors)
sys.exit(int(bool(errors)))
