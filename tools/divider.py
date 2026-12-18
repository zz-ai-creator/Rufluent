"""Check divider text, layout, style, and painted bounds against the pinned Web matrix."""
from pathlib import Path
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/divider")
entry = Path("examples/divider/App.ruvue")
reference = Path("target/divider/divider-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
files = [reference, entry, entry.with_name("Content.ruvue"),Path("examples/probes/SeparatorOrientation.ruvue"), Path("apps/fixtures/divider/App.ruvue"), Path("tools/divider.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/foundations/RDivider.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("divider.cjs","divider.jsx","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),version=ref["version"],cases={},issues=[],
              sources={p.as_posix():digest(p) for p in files})


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


consumer = root / engine
consumer.mkdir(parents=True, exist_ok=True)
for file in ("App.ruvue", "Content.ruvue", "lib.rs", "Cargo.toml"):
    source = entry.with_name(file)
    report["sources"][source.as_posix()] = digest(source)
    (consumer/file).write_bytes(source.read_bytes().replace(b"../../crates/", b"../../../crates/"))
entry = consumer / "App.ruvue"

for key,case in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    web = root / (key+".png")
    assert case["hashes"] == [digest(web)]*5 and len(case["rows"]) == 16

    def run(action,*args):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,
               "--theme",theme,"--scale",ratio,"--engine",engine,"--json",*args]
        result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=200)
        data = json.loads(result.stdout)
        if result.returncode or not data["ok"] or data["engine"]!=engine:
            raise RuntimeError(data["diagnostics"])
        return data


    nodes = run("tree")["elements"]
    separators = [n for n in nodes if n["role"]=="Separator"]
    ids = {n["elementId"]:n for n in nodes if n["elementId"]}
    path = root/(key+"-"+engine+".png")
    run("render","--output",str(path))
    images = [Image.open(p).convert("RGB") for p in (web,path)]
    assert all(im.size==(480*scale,1024*scale) for im in images)
    rows,steps = [],[]
    for i,(node,row) in enumerate(zip(separators,case["rows"],strict=True)):
        vertical = row["orientation"]=="vertical"
        box = node["layoutBounds"]
        label = node["labelledBy"]
        wrapper = ids[label]["layoutBounds"] if label else None
        assert bool(label)==row["labelled"] and row["role"]=="separator"
        errors = [abs(a-b) for a,b in zip(edges(box),edges(row["box"]))]
        if label:
            assert node["label"]==row["text"]
            errors.extend(abs(a-b) for a,b in zip(edges(wrapper),edges(row["wrapper"])))
            color = "#"+bytes(map(int,re.findall(r"\d+",row["color"]))).hex()
            steps.append({"assertStyle":dict(label=row["text"],color=color,
                                              fontSize=int(row["fontSize"][:-2]),fontWeight=int(row["fontWeight"]))})
        x,y = i%2*240*scale,i//2*128*scale
        cell = (x,y,x+240*scale,y+128*scale)
        regions = [cell]
        if label:
            axis = int(vertical)
            bounds = edges(row["wrapper"])
            first,last = list(cell),list(cell)
            first[axis+2] = round((bounds[axis]-6)*scale)
            last[axis] = round((bounds[axis+2]+6)*scale)
            regions = [first,last]
        segments = []
        stroke = tuple(map(int,re.findall(r"\d+",row["stroke"])))
        for region in regions:
            lines,colors = [],[]
            for image in images:
                crop = image.crop(region)
                ink = ImageChops.difference(crop,Image.new("RGB",crop.size,image.getpixel((1,1)))).getbbox()
                if not ink:
                    lines.append(None)
                    colors.append(None)
                    continue
                a,b,c,d = ink
                lines.append(ink)
                colors.append(crop.getpixel(((a+c)//2,(b+d)//2)))
            error = max(abs(a-b) for a,b in zip(*lines))/scale if all(lines) else None
            thickness = [((line[2]-line[0]) if vertical else (line[3]-line[1])) if line else None for line in lines]
            segments.append(dict(bounds=lines,colors=colors,error=error,thickness=thickness))
            if error is None or error>1 or colors!=[stroke]*2 or thickness!=[scale]*2:
                report["issues"].append([key,i,"stroke",len(segments)-1])
        if max(errors)>1:
            report["issues"].append([key,i,"geometry"])
        caption = []
        if label:
            for image,bounds in zip(images,[row["wrapper"],wrapper]):
                area = tuple(round(v*scale) for v in edges(bounds))
                part = image.crop(area)
                mark = ImageChops.difference(part,Image.new("RGB",part.size,image.getpixel((1,1)))).getbbox()
                assert mark
                caption.append([v+area[j%2] for j,v in enumerate(mark)])
            if max(abs(a-b) for a,b in zip(*caption))>scale:
                report["issues"].append([key,i,"caption"])
        diff = ImageChops.difference(*(im.crop(cell) for im in images))
        changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
        if changed:
            report["issues"].append([key,i,"pixels",changed])
        rows.append(dict(peak=max(v for _,v in diff.getextrema()),box=box,caption=caption,wrapper=wrapper,labelledBy=label,text=node["label"],role=node["role"],
                         orientation=node.get("orientation"),edgeError=max(errors),segments=segments,changedPixels=changed))
    scenario=consumer/(key+".json")
    scenario.write_text(json.dumps(steps))
    checks=run("test","--scenario",str(scenario))
    if checks["ok"]:
        assert len(checks["steps"])==len(steps) and all(step["ok"] for step in checks["steps"])
    report["cases"][key]=dict(rows=rows,styles=steps,styleErrors=checks.get("diagnostics",[]),image=digest(path))
report["orientationMissing"]=sum(n["orientation"]!=w["orientation"] for k,c in report["cases"].items()
                                 for n,w in zip(c["rows"],ref["cases"][k]["rows"],strict=True))
Path(f"target/divider/divider-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:4],report["orientationMissing"])
sys.exit(int(bool(report["issues"] or report["orientationMissing"] or any(c["styleErrors"] for c in report["cases"].values()))))
