"""Check presence-badge text, layout, style, and painted bounds against the pinned Web matrix."""
from pathlib import Path
import json
import re
import sys

from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine = sys.argv[1:]
root = Path("target/presence-slot")
entry = Path("examples/presence-badge/Custom.ruvue")
reference = Path("target/presence-slot/presence-slot-react.json")
ref = json.loads(reference.read_bytes())
assert ref["version"] == "9.75.0" and set(ref["cases"]) == {"light-1","light-2","dark-1","dark-2"}
pages=("Custom",)
files = [*[Path(folder)/"presence-badge"/(name+".ruvue") for folder in ("examples","apps/fixtures") for name in pages],
         reference, Path("examples/probes/AvatarRole.ruvue"), Path("tools/presence_slot.py"),
         Path("tools/preview.py"), Path("crates/rufluent/components/feedback/RPresenceBadge.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("tools/reference") / n for n in ("presence-slot.cjs","presence-slot.jsx","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),version=ref["version"],cases={},issues=[],
              sources={p.as_posix():digest(p) for p in files})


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



    path=root/(key+"-"+engine+".png")
    run("render","--output",str(path))
    badges=[node for node in run("tree")["elements"] if node["role"]=="Image"]
    assert len(badges)==len(case["rows"])
    images=[Image.open(p).convert("RGB") for p in (web,path)]
    assert all(im.size==(384*scale,96*scale) for im in images)
    rows=[]
    for i,row in enumerate(case["rows"]):
        assert badges[i]["label"]==row["label"] and not badges[i]["accessibilityHidden"]
        assert row["path"]=="M0 0H20V20H0Z"
        x=(i%8*48+16)*scale
        y=(i//8*48+16)*scale
        rect=(x,y,x+16*scale,y+16*scale)
        rgb=tuple(map(int,re.findall(r"\d+",row["color"])))
        counts=[sum(n for n,c in im.crop(rect).getcolors(1024) if c!=rgb) for im in images]
        if any(counts):
            report["issues"].append([key,i,counts])
        rows.append(dict(mismatched=counts,expected=rgb))
    report["cases"][key]=dict(rows=rows,image=digest(path))
Path(f"target/presence-slot/presence-slot-{engine}.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,len(report["issues"]),report["issues"][:4])
sys.exit(int(bool(report["issues"])))
