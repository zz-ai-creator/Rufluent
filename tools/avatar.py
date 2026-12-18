"""Check avatar text, layout, style, and painted bounds against the pinned Web matrix."""
from pathlib import Path
import os
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import shutil
import subprocess

os.environ.setdefault("RUVUE_CACHE_DIR", str(Path("target/ruvue").resolve()))
cli, renderer, engine = sys.argv[1:]
root = Path(".local/m10/avatar")
entry = Path("examples/avatar/App.ruvue")
reference = Path("catalog/avatar-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
files = [entry.with_name("Cargo.toml"),Path("crates/rufluent/icons/RPerson.ruvue"),reference, entry, Path("examples/probes/AvatarRole.ruvue"), Path("apps/fixtures/avatar/App.ruvue"), Path("tools/avatar.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/foundations/RAvatar.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("avatar.cjs","avatar.jsx","stable.cjs","package-lock.json")]]
out = Path("target") / ("avatar-"+engine)
out.mkdir(parents=True,exist_ok=True)
for file in ("App.ruvue","Cargo.toml","lib.rs"):
    shutil.copyfile(entry.parent/file,out/file)
files.append(Path("crates/rufluent/components/foundations/RAvatarContent.ruvue"))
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
    assert case["hashes"] == [digest(web)]*5 and len(case["rows"]) == 48

    def run(action,*args):
        cmd = [cli,action,"--manifest-path",str(out/"Cargo.toml"),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = subprocess.run(cmd,capture_output=True,encoding="utf8",timeout=200)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data


    nodes = run("tree")["elements"]
    cells = [i for i,n in enumerate(nodes) if n["layoutBounds"]["width"]==144 and n["layoutBounds"]["height"]==144]
    assert len(cells)==48,len(cells)
    path = out/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    assert all(im.size==(864*scale,1152*scale) for im in images)
    rows = []
    for i,(start,end,row) in enumerate(zip(cells,cells[1:]+[len(nodes)],case["rows"],strict=True)):
        children=nodes[start+1:end]
        text="".join(n["text"] or "" for n in children)
        if (children[0]["role"]!="Image" or children[0]["label"]!=row["label"] or
                children[0]["focused"] or children[0]["accessibilityHidden"] or
                not children[-1]["accessibilityHidden"]):
            report["issues"].append([key,i,"image semantics"])
        box=children[0]["layoutBounds"]
        delta=max(abs(a-b) for a,b in zip(edges(box),edges(row["box"])))
        x,y=144*scale*(i%6),144*scale*(i//6)
        crops=[im.crop((x,y,x+144*scale,y+144*scale)) for im in images]
        bounds=[ink(im) for im in crops]
        assert all(bounds),(i,bounds)
        ink_error=max(abs(a-b) for a,b in zip(*bounds))/scale
        samples=[]
        for crop,(a,b,c,d) in zip(crops,bounds):
            samples.append(crop.getpixel(((a+c)//2,b+scale)))
        expected=tuple(map(int,re.findall(r"\d+",row["fill"])))
        fills=[]
        for crop in crops:
            # Inscribe a square covering half the diameter to exclude the rounded edge.
            half=round(row["box"]["width"]*scale/4)
            center=72*scale
            area=crop.crop((center-half,center-half,center+half,center+half))
            fills.append(max(area.getcolors(area.width*area.height))[1])
        if fills!=[expected,expected]:
            report["issues"].append([key,i,"interior",fills])
        if text!=row["text"] or max(delta,ink_error)>1 or samples!=[expected,expected]:
            report["issues"].append([key,i,text,delta,ink_error,samples])
        diff=ImageChops.difference(*crops)
        changed=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
        if changed:
            report["issues"].append([key,i,"pixels",changed])
        rows.append(dict(text=text,box=box,edgeError=delta,ink=bounds,inkError=ink_error,
                         fills=fills,samples=samples,changedPixels=changed,role=children[0]["role"],label=children[0]["label"]))
    report["cases"][key]=dict(rows=rows,image=digest(path))
report["semanticsMissing"]=sum(n["role"]!="Image" or n["label"]!=w["label"] for k,c in report["cases"].items()
                              for n,w in zip(c["rows"],ref["cases"][k]["rows"],strict=True))
(out/"results.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:4],report["semanticsMissing"])
sys.exit(int(bool(report["issues"] or report["semanticsMissing"])))
