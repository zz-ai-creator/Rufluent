"""Check presence-badge text, layout, style, and painted bounds against the pinned Web matrix."""
from pathlib import Path
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/presence-badge")
entry = Path("examples/presence-badge/App.ruvue")
reference = Path("target/presence-badge/presence-badge-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
pages=("App","More","OutOfOffice","OutOfOfficeMore")
files = [*[Path(folder)/"presence-badge"/(name+".ruvue") for folder in ("examples","apps/fixtures") for name in (*pages,'All')],
         reference, Path("examples/probes/AvatarRole.ruvue"), Path("tools/presence_badge.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/feedback/RPresenceBadge.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("presence-badge.cjs","presence-badge.jsx","stable.cjs","package-lock.json")]]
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
    assert case["hashes"] == [digest(web)]*5 and len(case["rows"]) == 96

    def run(action,*args):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=200)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data



    rows,hashes=[],[]
    browser=Image.open(web).convert("RGB")
    source=Path("crates/rufluent/components/feedback/RPresenceBadge.ruvue").read_text()
    paths=re.findall(r'<svg .*?viewBox="([^"]+)"><path fill="currentColor" d="([^"]+)"',source)
    assert len(paths)==40
    combined=Image.new("RGB",browser.size)
    for part,name in enumerate(pages):
        entry=entry.with_name(name+".ruvue")
        nodes=run("tree")["elements"]
        path=root/(key+"-"+engine+"-"+name+".png")
        run("render","--output",str(path))
        hashes.append(digest(path))
        native=Image.open(path).convert("RGB")
        assert native.size==(288*scale,192*scale)
        combined.paste(native,(0,part*192*scale))
        cells=[i for i,n in enumerate(nodes) if n["layoutBounds"]["width"]==48 and n["layoutBounds"]["height"]==48]
        assert len(cells)==24
        for i,start in enumerate(cells):
            j=part*24+i
            row=case["rows"][j]
            badge,back,icon,group,svg=nodes[start+1:start+6]
            assert not badge["accessibilityHidden"] and icon["accessibilityHidden"] and svg["accessibilityHidden"]
            assert not badge["focused"]
            branch,variant=divmod(svg["template"]-icon["template"]-2,5)
            assert variant<4 and group["template"]==icon["template"]+1+5*branch
            index=4*branch+variant
            assert 0<=index<len(paths) and paths[index]==(row["viewBox"],row["path"]),(key,j,index)
            def translated(node):
                b=node["layoutBounds"].copy()
                b["y"]+=part*192
                return b
            box,mark,backing=map(translated,(badge,svg,back))
            inset=0 if row["size"]=="tiny" else 1
            frame=row["box"]
            inner=dict(x=frame["x"]+inset,y=frame["y"]+inset,width=frame["width"]-2*inset,height=frame["height"]-2*inset)
            error=max(abs(a-b) for u,v in [(box,frame),(mark,row["icon"]),(backing,inner)]
                      for a,b in zip(edges(u),edges(v)))
            x,y=48*scale*(i%6),48*scale*(i//6)
            crops=[im.crop((x,t,x+48*scale,t+48*scale)) for im,t in
                   [(browser,y+part*192*scale),(native,y)]]
            spans=[ink(im) for im in crops]
            assert all(spans),(key,j)
            extent=max(abs(a-b) for a,b in zip(*spans))/scale
            rgb=tuple(map(int,re.findall(r"\d+",row["color"])))
            counts=[dict((c,n) for n,c in im.getcolors(im.width*im.height)).get(rgb,0) for im in crops]
            diff=ImageChops.difference(*crops)
            changed=sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
            if max(error,extent)>1 or not min(counts):
                report["issues"].append([key,j,error,extent,counts])
            rows.append(dict(box=box,icon=mark,backing=backing,asset=index,edgeError=error,
                             ink=spans,inkError=extent,solidPixels=counts,changedPixels=changed,
                             role=badge["role"],label=badge["label"]))
    entry=entry.with_name("All.ruvue")
    captures=[]
    for attempt in range(3):
        nodes=run("tree")["elements"]
        assert len(nodes)==3+96*6
        for j,row in enumerate(rows):
            start=3+6*j
            cell,badge,back,icon,group,svg=nodes[start:start+6]
            assert badge["layoutBounds"]==row["box"] and svg["layoutBounds"]==row["icon"]
            assert back["layoutBounds"]==row["backing"]
            assert badge["role"]==row["role"] and badge["label"]==row["label"]
            assert not badge["accessibilityHidden"] and icon["accessibilityHidden"] and svg["accessibilityHidden"]
            assert not badge["focused"]
            branch,variant=divmod(svg["template"]-icon["template"]-2,5)
            assert variant<4 and branch*4+variant==row["asset"]
        path=root/f"{key}-{engine}-all-{attempt}.png"
        run("render","--output",str(path))
        image=Image.open(path).convert("RGB")
        assert image.size==combined.size and ImageChops.difference(image,combined).getbbox() is None
        captures.append(digest(path))
    report["cases"][key]=dict(rows=rows,images=hashes,fullCaptures=captures)
report["differentPixels"]={key:sum(row["changedPixels"] for row in case["rows"]) for key,case in report["cases"].items()}
report["semanticsMissing"]=sum(n["role"]!="Image" or n["label"]!=w["label"] for k,c in report["cases"].items()
                              for n,w in zip(c["rows"],ref["cases"][k]["rows"],strict=True))
Path(f"target/presence-badge/presence-badge-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:4],report["semanticsMissing"])
sys.exit(int(bool(report["issues"] or report["semanticsMissing"] or any(report["differentPixels"].values()))))
