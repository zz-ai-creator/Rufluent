"""Check badge text, layout, style, and painted bounds against the pinned Web matrix."""
from pathlib import Path
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/badge")
entry = Path("examples/badge/App.ruvue")
folder = root / engine
folder.mkdir(parents=True, exist_ok=True)
for name in ("Cargo.toml","lib.rs","App.ruvue"):
    file = entry.parent/name
    (folder/name).write_bytes(file.read_bytes().replace(b"../../crates/", b"../../../crates/"))
reference = Path("target/badge/badge-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
files = [Path("crates/rufluent/components/foundations/RBadgeSurface.ruvue"), reference, entry, entry.with_name("Cargo.toml"), Path("apps/fixtures/badge/App.ruvue"), Path("tools/badge.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/foundations/RBadge.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("badge.cjs","badge.jsx","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),version=ref["version"],cases={},issues=[],
              sources={p.as_posix():digest(p) for p in files})


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


def ink(im):
    return ImageChops.difference(im, Image.new("RGB",im.size,im.getpixel((0,0)))).getbbox()


for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    web = root / (key+".png")
    assert case["hashes"] == [digest(web)]*5 and len(case["rows"]) == 41

    def run(action,*args):
        cmd = [cli,action,str(folder/"App.ruvue"),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=200)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data

    nodes = run("tree")["elements"]
    starts = [i for i,n in enumerate(nodes) if n["layoutBounds"]["height"]==40 and n["layoutBounds"]["width"]==240]
    assert len(starts)==41
    path = root/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    assert all(im.size==(240*scale,1640*scale) for im in images)
    rows,steps = [],[]
    for i,(start,end,row) in enumerate(zip(starts,starts[1:]+[len(nodes)],case["rows"],strict=True)):
        children = nodes[start+1:end]
        rect = (0,40*i*scale,240*scale,40*(i+1)*scale)
        crops = [im.crop(rect) for im in images]
        bounds = [ink(im) for im in crops]
        actual = children[1]["layoutBounds"]
        assert children[0]["layoutBounds"] == actual
        text = "".join(n["text"] or "" for n in children)
        assert text == row["text"], (key,i,text)
        visible = "".join(n["label"] or "" for n in children if n["type"]=="text" and not n["accessibilityHidden"])
        assert visible == text and not any(n["focused"] for n in children), (key,i,visible)

        if text and sum(n["text"]==text for n in nodes)==1:
            color = bytes(map(int,re.findall(r"\d+",row["color"]))).hex()
            steps.append({"assertStyle":dict(label=text,color="#"+color,fontSize=int(row["fontSize"][:-2]),
                                             fontWeight=int(row["fontWeight"]))})
        delta = max(abs(a-b) for a,b in zip(edges(actual),edges(row)))
        ink_error = (max(abs(a-b) for a,b in zip(*bounds))/scale if all(bounds)
                     else 0 if bounds[0]==bounds[1] else 240)
        mark = None
        if row["mark"]:
            icons = [n["layoutBounds"] for n in children if n["layoutBounds"]["width"] == 8
                     and n["layoutBounds"]["height"] == 8]
            if len(icons) != 2 or icons[0] != icons[1]:
                raise ValueError((key,i,icons))
            icon = icons[0]
            mark = [icon[k] for k in ("x","y","width","height")]
            delta = max(delta, *(abs(a-b) for a,b in zip(mark,row["mark"],strict=True)))
            x,y,w,h = row["mark"]
            point = (round((x+w/2)*scale),round((y+h/2)*scale))
            if any(im.getpixel(point)!=(168,85,247) for im in images):
                raise ValueError(("Missing icon center",key,i,point))
        points = {"top":(int((row["x"]+row["width"]/2)*scale),int(row["y"]*scale)),
                  "fill":(int((row["x"]+2)*scale),int((row["y"]+row["height"]/2)*scale))}
        samples = {name:[im.getpixel(point) for im in images] for name,point in points.items()}
        if max(delta,ink_error)>1 or any(a!=b for a,b in samples.values()):
            report["issues"].append([key,i,delta,ink_error,samples])
        diff = ImageChops.difference(*crops)
        changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
        peak = [maximum for _,maximum in diff.getextrema()]
        if changed:
            report["issues"].append([key,i,"pixels",changed])
        rows.append(dict(text=text,box=actual,mark=mark,edgeError=delta,ink=bounds,inkError=ink_error,
                         samples=samples,changedPixels=changed,peak=peak))
    scenario=folder/(key+".json")
    scenario.write_text(json.dumps(steps))
    checks=run("test","--scenario",str(scenario))["steps"]
    assert len(checks)==len(steps) and all(step["ok"] for step in checks)
    report["cases"][key]=dict(rows=rows,styles=steps,image=digest(path))
Path(f"target/badge/badge-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:4])
sys.exit(int(bool(report["issues"])))
