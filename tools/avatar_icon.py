"""Check avatar-icon text, layout, style, and painted bounds against the pinned Web matrix."""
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
root = Path(".local/m10/avatar-icon")
entry = Path("examples/avatar-icon/App.ruvue")
reference = Path("catalog/avatar-icon-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
files = [entry.with_name("Cargo.toml"),Path("crates/rufluent/icons/RPerson.ruvue"),reference, entry, Path("examples/probes/AvatarRole.ruvue"), Path("apps/fixtures/avatar-icon/App.ruvue"), Path("tools/avatar_icon.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/foundations/RAvatar.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("avatar-icon.cjs","avatar-icon.jsx","stable.cjs","package-lock.json")]]
out = Path("target") / ("avatar-icon-"+engine)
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
    assert case["hashes"] == [digest(web)]*5 and len(case["rows"]) == 18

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
    assert len(cells)==18,len(cells)
    path = out/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    assert all(im.size==(864*scale,432*scale) for im in images)
    rows = []
    for i,(start,end,row) in enumerate(zip(cells,cells[1:]+[len(nodes)],case["rows"],strict=True)):
        children=nodes[start+1:end]
        text="".join(n["text"] or "" for n in children)
        if (children[0]["role"]!="Image" or children[0]["label"]!=row["label"] or
                children[0]["focused"] or children[0]["accessibilityHidden"] or
                not children[-1]["accessibilityHidden"]):
            report["issues"].append([key,i,"image semantics"])
        box=children[0]["layoutBounds"]
        assert not text and not row["text"] and row["path"] in Path("crates/rufluent/icons/RPerson.ruvue").read_text()
        icon=children[-1]["layoutBounds"]
        delta=max(abs(a-b) for keybox,actual in (("box",box),("icon",icon))
                  for a,b in zip(edges(actual),edges(row[keybox])))
        fill=tuple(map(int,re.findall(r"\d+",row["fill"])))
        rect=tuple(round(x*scale) for x in edges(row["icon"]))
        crops=[im.crop(rect) for im in images]
        masks=[ImageChops.difference(im,Image.new("RGB",im.size,fill)) for im in crops]
        spans=[im.getbbox() for im in masks]
        assert all(spans),(key,i,spans)
        extent=max(abs(a-b) for a,b in zip(*spans))/scale
        samples=[im.getpixel((im.width//2,0)) for im in crops]
        diff=ImageChops.difference(*crops)
        changed=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
        if max(delta,extent)>1 or samples!=[fill,fill]:
            report["issues"].append([key,i,delta,extent,samples])
        if changed:
            report["issues"].append([key,i,"pixels",changed])
        rows.append(dict(box=box,icon=icon,edgeError=delta,ink=spans,inkError=extent,
                         samples=samples,changedPixels=changed))
    report["cases"][key]=dict(rows=rows,image=digest(path))
(out/"results.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:3])
sys.exit(int(bool(report["issues"])))
