"""Replay the React menu traces, checking every state before accepting events."""
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli, renderer, engine, mode = sys.argv[1:]
folder = Path("examples/menu-advanced")
entry = folder/("App.ruvue" if mode=="nested" else mode.title()+".ruvue")
ref = Path("catalog/menu-advanced-react.json")
web = json.loads(ref.read_text())
assert web["version"]=="9.75.0"
root = Path(".local/m10/menu-advanced")
files = [ref,Path(__file__).resolve().relative_to(Path.cwd()),Path("tools/preview.py"),
         *folder.glob("*.ruvue"), *Path("crates/rufluent/components/overlay").glob("RMenu*.ruvue"),
         Path("crates/rufluent/components/RTheme.ruvue"),Path("crates/rufluent/icons/RArrow.ruvue"),
         *[Path("tools/reference")/n for n in ("menu-advanced.cjs","menu-advanced.jsx","stable.cjs","package-lock.json")]]
report = dict(engine=engine,cliSha256=digest(Path(cli)),mode=mode,version=web["version"],browser=web["browser"],
              sources={p.as_posix():digest(p) for p in sorted(files)},cases={},issues=[])
for scheme in ("light","dark"):
    for scale in (1,2):
        key = f"{mode}-{scheme}-{scale}"
        trace = web["cases"][key]
        assert len(trace)==(9 if mode=="nested" else 5)
        path = root/f"{key}-{engine}.json"
        cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--theme",scheme,
               "--scale",str(scale),"--engine",engine,"--scenario",str(path),"--json"]
        rows = report["cases"][key] = []
        keys = []
        for i,state in enumerate(trace):
            if i:
                keys.append({"key":state["action"]})
            target = root/f"{key}-{i}-{engine}.png"
            steps = list(keys)
            if "frames" in state:
                steps.append({"screenshot":target.as_posix()})
            expected = [r for r in state["rows"] if r["role"]!="SPAN"]
            steps.extend({"inspect":r["label"]} for r in expected)
            steps.append({"assertFocused":state["focus"]})
            path.write_text(json.dumps(steps))
            proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
            data = json.loads(proc.stdout)
            if data.get("engine")!=engine:
                raise RuntimeError(data.get("diagnostics"))
            events = [e["args"] if e["name"]=="checkedValueChange" else e["args"][0]
                      for e in data.get("events",[]) if e["name"] in ("checkedValueChange","activate")
                      and (mode=="nested" or e["name"]=="checkedValueChange")]
            result = dict(events=events,action=state["action"],nodes=[])
            rows.append(result)
            if events!=state["events"]:
                report["issues"].append([key,i,"events",events])
            if not data["ok"]:
                result["failure"]=data["diagnostics"]
                report["issues"].append([key,i,data["diagnostics"][0]["message"]])
                continue
            assert len(steps)==len(data["steps"])
            for r,node in zip(expected,[n for n in data["steps"] if n["action"]=="inspect"],strict=True):
                sem=node["semantics"]
                role={"BUTTON":"Button","menuitem":"MenuItem","menuitemcheckbox":"MenuItemCheckbox"}[r["role"]]
                result["nodes"].append(dict(label=r["label"],bounds=node["bounds"],semantics=sem))
                if sem["role"]!=role or any(r[k]!=None and sem.get(k)!=(r[k]=="true") for k in ("expanded","checked")):
                    report["issues"].append([key,i,"semantics",r["label"]])
                if max(abs(node["bounds"][k]-r[k]) for k in ("x","y","width","height"))>1:
                    report["issues"].append([key,i,"geometry",r["label"]])
            if "frames" in state:
                source=root/f"{key}-{i}.png"
                assert state["frames"]==[digest(source)]*5
                images=[Image.open(f).convert("RGB") for f in (source,target)]
                assert all(im.size==(400*scale,360*scale) for im in images)
                result["native"]=digest(target)
                result["changedPixels"]=sum(n for n,c in ImageChops.difference(*images).getcolors(400*360*scale*scale) if c!=(0,0,0))
                if mode=="nested":
                    for r in expected:
                        if r["label"] not in ("More","Save"):
                            continue
                        x,y,w,h=[round(r[k]*scale) for k in ("x","y","width","height")]
                        for name,point in (("outer",(x-scale,y+h//2)),("edge",(x,y+h//2)),("fill",(x+w//2,y+h//2))):
                            pair=[im.getpixel(point) for im in images]
                            tag=r["label"]+"-"+name
                            result[tag]=pair
                            if pair[0]!=pair[1]:
                                report["issues"].append([key,i,tag,pair])
                for r in state["rows"]:
                    if r["role"]!="SPAN":
                        continue
                    x,y,w,h=[round(r[k]*scale) for k in ("x","y","width","height")]
                    def ink(im):
                        crop=im.crop((x,y,x+w,y+h))
                        bg=Image.new("RGB",crop.size,crop.getpixel((0,0)))
                        return ImageChops.difference(crop,bg).convert("L").point(lambda v:255 if v>32 else 0).getbbox()
                    a,b=map(ink,images)
                    result[r["label"]]=[a,b]
                    if not a or not b or max(abs(u-v) for u,v in zip(a,b))>scale:
                        report["issues"].append([key,i,"icon",r["label"],a,b])
Path(f"catalog/menu-{mode}-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,mode,len(report["issues"]),report["issues"][:4])
sys.exit(int(bool(report["issues"])))
