"""Check the persistent Gallery rail against React using existing matrix frames."""
from pathlib import Path
from PIL import Image, ImageChops
import sys,json,hashlib,tempfile,os
from html import escape
from urllib.parse import quote
from collections import Counter

if not __debug__:
    raise RuntimeError("Enable assertions")
native, web = map(Path,sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust",prefix="gallery-rail-")).resolve()
print(out,flush=True)
focus = dict(type=1,spinner=2,radios=3,fields=4,numbers=5,cards=6,accordion=7,tabs=8,
             drawer=0,messages=0,lists=0,choices=0)
modes = {"light-1","light-2","dark-1","dark-2"}
def read(file):
    return json.loads(file.read_bytes())

def load(file,digest):
    assert hashlib.sha256(file.read_bytes()).hexdigest()==digest
    with Image.open(file) as im:
        assert im.size==(880*scale,640*scale)
        return im.crop((0,0,220*scale,640*scale)).convert("RGB")

inventory=read(native/"report.json")
assert set(inventory)==modes
rows={}
gaps={}
groups={}

def figure(path,caption):
    url=escape(quote(Path(os.path.relpath(path,out)).as_posix()))
    return (f'<figure><figcaption>{caption}</figcaption><a href="{url}">'
            f'<img loading="lazy" src="{url}" alt="{caption}"></a></figure>')
for mode,views in inventory.items():
    theme,ratio=mode.split("-")
    scale=int(ratio)
    assert len(views)==57 and views.keys()==inventory["light-1"].keys()
    trees=read(native/(mode+".regions.json"))
    sheets={}
    for view,digest in views.items():
        state=focus.get(view,view if view in ("dialog","overlay","popover") else "rest")
        if state not in sheets:
            key=mode+"-"+str(state)
            data=read(web/(key+".json"))
            assert (data["state"],data["version"],data["theme"],data["scale"])==(state,"9.75.0",theme,scale)
            assert len(data["cells"])==13 and data["hashes"]==[data["hashes"][0]]*5
            sheets[state]=data,load(web/(key+".png"),data["hashes"][0])
        data,screen=sheets[state]
        name=mode+"-"+view+".png"
        frame=trees[name]
        assert frame["sha256"]==digest
        nodes=frame["nodes"]
        # The focused button paints last. Compare the rail in layout order.
        items=nodes[3:5]+sorted([n for n in nodes if n["role"]=="Button"][:11],key=lambda n:n["layoutBounds"]["y"])
        assert len(items)==13 and len({n["id"] for n in items})==13
        if state not in ("dialog","overlay"):
            assert data["ax"][:11]==[c["label"] for c in data["cells"][2:]]
        src=load(native/name,digest)
        r,g,b=ImageChops.difference(src,screen).split()
        diff=ImageChops.lighter(r,ImageChops.lighter(g,b))
        # Subtract the union of the React boxes and their focus margins.
        mask=Image.new("L",diff.size,255)
        for cell in data["cells"]:
            x,y,w,h=cell["box"]
            mask.paste(0,tuple(round(q*scale) for q in (x-4,y-4,x+w+4,y+h+4)))
        remaining=ImageChops.multiply(mask,diff)
        histogram=remaining.histogram()
        gaps[f"{mode}/{view}"]=dict(state=state,pixels=mask.histogram()[255],over8=sum(histogram[9:]),
            over1=sum(histogram[2:]),peak=remaining.getextrema()[1],bounds=remaining.getbbox(),changed=sum(histogram[1:]))
        gap=gaps[f"{mode}/{view}"]
        assert gap["pixels"]>0
        gap["limit"]=8 if state in ("dialog","popover") else 1
        gap["failed"]=gap["peak"]>gap["limit"]
        fingerprint=hashlib.sha256(src.tobytes()).hexdigest()
        group=groups.setdefault((mode,state,fingerprint),dict(views=[],problems=[],examples=[]))
        group["views"].append(view)
        if gap["failed"]:
            group["problems"].append(f'{view} · 侧栏间隙 · Δ {gap["peak"]} > {gap["limit"]} · {gap["bounds"]}')
        for i,(node,cell) in enumerate(zip(items,data["cells"])):
            issues=[]
            label=cell["label"]
            if node["label"]!=label:issues.append("name")
            if node["focused"]!=cell["focused"] or cell["focused"]!=(i>=2 and i-2==state):issues.append("focus")
            if i>=2:
                if node["disabled"] or cell["disabled"]:issues.append("disabled")
                if state not in ("dialog","overlay") and (node["accessibilityHidden"] or label not in data["ax"]):issues.append("AX")
            font=[["28px","600","36px"],["12px","400","16px"],["14px","600","20px"]][min(i,2)]
            if cell["font"]!=font:issues.append("font")
            x,y,w,h=cell["box"]
            box=node["layoutBounds"]
            dx,dy=box["x"]-x,box["y"]-y
            edge=max(abs(dx),abs(dy),abs(dx+box["width"]-w),abs(dy+box["height"]-h))
            if edge>1:issues.append("geometry")
            roi=diff.crop(tuple(round(q*scale) for q in (x-4,y-4,x+w+4,y+h+4)))
            count=sum(roi.histogram()[9:])
            if count*100>roi.width*roi.height:issues.append("pixels")
            flat=0
            if i>=2:
                flat=max(diff.getpixel((int(a*scale),int(b*scale))) for a,b in
                         [(x+w/2,y),(x+w/2,y+h-1),(x+6,y+h/2)])
                if flat>1:issues.append("flat")
            if issues:
                group["problems"].append(f'{view} · {label} · {", ".join(issues)} · {count}/{roi.width*roi.height} · Δ {flat}')
            if i==0 and len(group["views"])==1:
                group["examples"]=[figure(web/f"{mode}-{state}.png","React"),
                                   figure(native/name,"Rufluent")]
            rows[f"{mode}/{view}/{i}"]=dict(label=label,state=state,issues=issues,over8=count,
                pixels=roi.width*roi.height,peak=roi.getextrema()[1],flatPeak=flat,edgeError=edge)
    assert len(sheets)==13
assert len(rows)==57*4*13
failed={k:v for k,v in rows.items() if v["issues"]}
(out/"report.json").write_text(json.dumps(rows,indent=2),encoding="utf8")
print(len(rows),len(failed),Counter(k.split("/")[1] for k in failed),Counter(q for r in failed.values() for q in r["issues"]))
(out/"gaps.json").write_text(json.dumps(gaps,indent=2),encoding="utf8")
assert len(gaps)==57*4
gap_failures=sum(g["failed"] for g in gaps.values())
print("rail gaps",len(gaps),gap_failures)
cards=[]
for (mode,state,_),group in groups.items():
    w,h=220*int(mode[-1]),640*int(mode[-1])
    problems=group["problems"]
    subtitle=", ".join(f'<a href="{escape(quote(Path(os.path.relpath(native/(mode+"-"+view+".png"),out)).as_posix()))}">{escape(view)}</a>'
                       for view in group["views"])
    status="failed" if problems else "passed"
    images="".join(group["examples"])
    details="<br>".join(map(escape,problems))
    cards.append(f'<article class="{status}" style="--w:{w}px;--h:{h}px"><h2>{mode} · {state}</h2>'
                 f'<p>{subtitle}</p><p>{details}</p><section>{images}</section></article>')
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Rufluent · Gallery 侧栏</title>
<style>body{margin:24px;background:#edf2f6;font:15px system-ui;color:#15283e}
article{margin:16px 0;padding:16px;background:white;border-left:4px solid #20785a;overflow:auto}
.failed{border-color:#ba3a22}.failed p:nth-of-type(2){color:#ba3a22}
section{display:flex;gap:12px}figure{margin:0}figcaption{padding:6px 0}
figure a{display:block;position:relative;overflow:hidden;width:var(--w);height:var(--h)}img{position:absolute}
#only:checked~.passed{display:none}</style><h1>Gallery · 侧栏分组对照</h1>"""
page+=f'<p>{len(rows)-len(failed)}/{len(rows)} 项通过 · 间隙 {len(gaps)-gap_failures}/{len(gaps)} · {len(groups)} 组 · 点击图片查看整帧</p>'
page+='<input type="checkbox" id="only"><label for="only">只看超限</label>'
(out/"index.html").write_text(page+"".join(cards)+"</html>",encoding="utf8")
raise SystemExit(int(bool(failed or gap_failures)))
