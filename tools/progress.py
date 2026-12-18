"""Check progress ranges, keyboard activation, paint and motion against React."""
import json
from pathlib import Path
import re
import sys
from PIL import Image, ImageChops
from evidence import digest
import preview

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/progress/App.ruvue")
root = Path("target/progress")
ref = json.loads((root/"reference.json").read_text())
reference_dir = root/ref["capture"]
if reference_dir.parent!=root or not reference_dir.name.startswith("reference-"):
    raise ValueError("Invalid capture directory")
if (root/"reference.json").read_bytes()!=(reference_dir/"reference.json").read_bytes():
    raise ValueError("Mismatched reference run")
files = [entry,entry.with_name("Progress.ruvue"),Path("tools/progress.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/p for p in ("RButton.ruvue","RTheme.ruvue","feedback/RProgressBar.ruvue")],
         *[Path("tools/reference")/p for p in ("progress.cjs","progress.jsx","stable.cjs","package-lock.json")]]
report = dict(capture=ref["capture"],version=ref["version"],engine=engine,browser=ref["browser"],cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
if ref["version"]!="9.75.0" or set(ref["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Invalid progress matrix")


consumer = root / engine
consumer.mkdir(exist_ok=True)
for name in ("Cargo.toml", "Limits.ruvue", "App.ruvue", "Progress.ruvue", "lib.rs"):
    file = entry.with_name(name)
    report["sources"][file.as_posix()] = digest(file)
    (consumer/name).write_bytes(file.read_bytes().replace(b"../../crates/", b"../../../crates/"))
entry = consumer / "App.ruvue"


def distance(pixel,target):
    return sum((v-c)**2 for v,c in zip(pixel,target))


def color(box):
    return tuple(map(int,re.findall(r"\d+",box["backgroundColor"])))


for key,states in ref["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    steps = []
    output = []
    for i,state in enumerate(states):
        if state["hashes"]!=[digest(reference_dir/f"{key}-{i}.png")]*5 or len(state["rows"])!=6:
            raise ValueError("Incomplete progress reference")
        if i:
            steps.extend([{"click":"Advance"}, {"advanceMs":300}])
        for item in state["rows"]:
            steps.append({"assertSemantics":dict(label=item["name"],role="ProgressBar",
                valueMin=item["min"],valueMax=item["max"],valueNow=float(item["value"]))})
        steps.append({"screenshot":(root/f"{key}-{i}-{engine}.png").as_posix()})
    steps.extend([{"key":"Tab"}, {"assertFocused":"Advance"}])
    motion = ref["motion"][key]
    if [frame["time"] for frame in motion] != [0,75,150,225,300]:
        raise ValueError("Incomplete motion reference")
    scenario = consumer/f"{key}.json"
    scenario.write_text(json.dumps(steps))
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
           "--theme",theme,"--scale",ratio,"--scenario",str(scenario),"--json"]
    proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    data = json.loads(proc.stdout)
    (consumer/f"{key}-trace.json").write_bytes(proc.stdout.encode())
    if proc.returncode or not data["ok"] or data["engine"]!=engine or len(data["steps"])!=45 or not all(s["ok"] for s in data["steps"]):
        raise RuntimeError(data["diagnostics"])
    if [(e["name"],e["args"]) for e in data["events"]]!=[("pressed",["Advance"])]*4:
        raise ValueError("Incorrect activation sequence")
    for i,state in enumerate(states):
        images = [Image.open((root if suffix else reference_dir)/f"{key}-{i}{suffix}.png").convert("RGB") for suffix in ("","-"+engine)]
        if any(im.size!=(240*scale,200*scale) for im in images):
            raise ValueError("Incorrect viewport")
        rows = []
        for item in state["rows"]:
            rail,bar = item["rail"],item["bar"]
            x,y,w,h = [int(rail[n]*scale) for n in ("x","y","width","height")]
            rect = (0,y-3*scale,240*scale,y+h+3*scale)
            bounds = []
            widths = []
            samples = []
            fill,canvas = color(bar),color(rail)
            for im in images:
                crop = im.crop(rect)
                bg = Image.new("RGB",crop.size,im.getpixel((0,0)))
                bounds.append(ImageChops.difference(crop,bg).getbbox())
                line = [im.getpixel((j,y+h//2)) for j in range(x,x+w)]
                widths.append(sum(distance(pixel,fill)<distance(pixel,canvas) for pixel in line))
                samples.append([line[5*scale],line[-5*scale]])
            delta = max(abs(a-b) for a,b in zip(*bounds))/scale
            expected = [fill if col<bar["width"] else canvas for col in (5,rail["width"]-5)]
            if (delta>1 or abs(widths[0]-widths[1])>scale or samples[0]!=samples[1]
                    or samples[0]!=expected or abs(widths[0]/scale-bar["width"])>1):
                report["issues"].append([key,i,y,delta,widths,samples])
            diff = ImageChops.difference(*(im.crop(rect) for im in images))
            changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
            if changed:
                report["issues"].append([key,i,item["name"],"pixels",changed])
            rows.append(dict(changedPixels=changed,peak=max(b for _,b in diff.getextrema()),reference=item,bounds=bounds,edgeError=delta,fillWidths=widths,samples=samples))
        output.append(dict(semantics=steps[i*9:i*9+6],frames=state["hashes"],native=digest(root/f"{key}-{i}-{engine}.png"),rows=rows))
    report["cases"][key]=output
    motion_steps = [{"click":"Advance"}]
    for sample in motion:
        ms = sample["time"]
        if ms:
            motion_steps.append({"advanceMs":75})
        motion_steps.append({"screenshot":(consumer/f"{key}-motion-{ms}.png").as_posix()})
    motion_file = consumer/f"{key}-motion.json"
    motion_file.write_bytes(json.dumps(motion_steps).encode())
    cmd[cmd.index("--scenario")+1] = str(motion_file)
    proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    (consumer/f"{key}-motion-trace.json").write_bytes(proc.stdout.encode())
    data = json.loads(proc.stdout)
    if (proc.returncode or not data["ok"] or data["engine"]!=engine
            or len(data["steps"])!=len(motion_steps) or not all(s["ok"] for s in data["steps"])):
        raise RuntimeError(data.get("diagnostics",[]))
    samples = []
    transfer = states[0]["rows"][0]
    rail = transfer["rail"]
    fill,canvas = color(transfer["bar"]),color(rail)
    x,y,w,h = [int(rail[n]*scale) for n in ("x","y","width","height")]
    for sample in motion:
        ms = sample["time"]
        path = f"{key}-motion-{ms}.png"
        if sample["hashes"] != [digest(reference_dir/path)]*5:
            raise ValueError("Unstable motion reference")
        frames = [Image.open(folder/path).convert("RGB") for folder in (reference_dir,consumer)]
        if any(im.size!=(240*scale,200*scale) for im in frames):
            raise ValueError("Incorrect animation viewport")
        widths = []
        for im in frames:
            line = [im.getpixel((j,y+h//2)) for j in range(x,x+w)]
            widths.append(sum(distance(px,fill)<distance(px,canvas) for px in line)/scale)
        diff = ImageChops.difference(*(im.crop((0,y-3*scale,240*scale,y+h+3*scale)) for im in frames))
        changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
        if max(abs(v-sample["width"]) for v in widths)>1 or abs(widths[0]-widths[1])>1:
            report["issues"].append([key,ms,"motion-width",widths])
        if changed:
            report["issues"].append([key,ms,"motion-pixels",changed])
        samples.append(dict(time=ms,cssWidth=sample["width"],paintedWidths=widths,
                            changedPixels=changed,native=digest(consumer/path)))
    report.setdefault("motion",{})[key]=samples

    tree = [cli,"tree",str(consumer/"Limits.ruvue"),"--backend","ruvis","--ruvis-path",renderer,
            "--engine",engine,"--theme",theme,"--scale",ratio,"--motion","no-preference","--json"]
    proc = preview.run(tree,capture_output=True,encoding="utf8",timeout=150)
    (consumer/f"{key}-limits.json").write_bytes(proc.stdout.encode())
    data = json.loads(proc.stdout)
    if proc.returncode or not data["ok"] or data["engine"]!=engine:
        raise RuntimeError(data.get("diagnostics",[]))
    nodes = data["elements"]
    bars = [n for n in nodes if n["role"]=="ProgressBar"]
    if len(bars)!=6:
        raise ValueError("Incomplete progress limits")
    limits = []
    for node,web in zip(bars,ref["limits"][key],strict=True):
        # Zero-width fills are absent from the visible tree. A fill shares its rail's row.
        index = nodes.index(node)
        following = nodes[index+1] if index+1<len(nodes) else None
        fill_width = (following["layoutBounds"]["width"] if following
                      and following["layoutBounds"]["y"]==node["layoutBounds"]["y"] else 0)
        # At t=0 the moving fill lies completely outside the clipped rail.
        # Measure the full layout width again at every visible phase below.
        expected_visible = 0 if web["now"] is None else web["width"]
        if abs(fill_width-expected_visible)>1 or node["focused"] or node["accessibilityHidden"]:
            report["issues"].append([key,web["name"],"visible-range",fill_width,expected_visible])
        values = [node.get(k) for k in ("valueMin","valueMax","valueNow")]
        # The scene exposes computed ARIA defaults for missing range bounds.
        expected = [web["min"],web["max"],web["now"]]
        computed = [0,100,None] if expected==[None,None,None] else expected
        if node["label"]!=web["name"] or values!=computed:
            report["issues"].append([key,web["name"],"range",values,computed])
        limits.append(dict(label=node["label"],declaredWeb=expected,scene=values,width=fill_width,webWidth=web["width"]))
    report.setdefault("limits",{})[key]=limits
    for preference in ("no-preference","reduce"):
        pending_steps = []
        for ms in (0,750,1500,2250,3000):
            if ms:
                pending_steps.append({"advanceMs":750})
            pending_steps.append({"screenshot":(consumer/f"{key}-{preference}-pending-{ms}.png").as_posix()})
        scenario = consumer/f"{key}-{preference}-pending.json"
        scenario.write_bytes(json.dumps(pending_steps).encode())
        tree[1] = "test"
        tree[tree.index("--motion")+1] = preference
        proc = preview.run([*tree,"--scenario",str(scenario)],capture_output=True,encoding="utf8",timeout=150)
        (consumer/f"{key}-{preference}-pending-trace.json").write_bytes(proc.stdout.encode())
        data = json.loads(proc.stdout)
        if (proc.returncode or not data["ok"] or data["engine"]!=engine
                or len(data["steps"])!=len(pending_steps) or not all(s["ok"] for s in data["steps"])):
            raise RuntimeError(data.get("diagnostics",[]))
        series = ref["pending"][key+"-"+preference]
        if [s["time"] for s in series]!=[0,750,1500,2250,3000]:
            raise ValueError("Missing indeterminate reference")
        for sample in series:
            ms = sample["time"]
            query = [*tree]
            query[1] = "tree"
            if ms:
                query.extend(["--advance-ms",str(ms)])
            proc = preview.run(query,capture_output=True,encoding="utf8",timeout=150)
            (consumer/f"{key}-{preference}-tree-{ms}.json").write_bytes(proc.stdout.encode())
            snapshot = json.loads(proc.stdout)
            if proc.returncode or not snapshot["ok"] or snapshot["engine"]!=engine:
                raise RuntimeError(snapshot.get("diagnostics",[]))
            elements = snapshot["elements"]
            rail = next(n for n in elements if n["role"]=="ProgressBar" and n["label"]=="Pending")
            child = elements[elements.index(rail)+1]
            visible = child["bounds"]["y"]==rail["bounds"]["y"]
            expected_visible = sample["x"]+sample["width"]>0 and sample["x"]<rail["bounds"]["width"]
            if rail["valueNow"] is not None or rail["accessibilityHidden"] or rail["focused"]:
                report["issues"].append([key,preference,ms,"pending-semantics"])
            position = child["bounds"]["x"] if visible else None
            width = child["layoutBounds"]["width"] if visible else None
            if visible!=expected_visible or (visible and (
                    abs(position-sample["x"])>1 or abs(width-sample["width"])>1)):
                report["issues"].append([key,preference,ms,"motion-geometry",position,width])
            report.setdefault("positions",{}).setdefault(key+"-"+preference,[]).append(
                dict(time=ms,x=position,width=width,webX=sample["x"],webWidth=sample["width"]))
            web_path = reference_dir/f"{key}-{preference}-{ms}.png"
            if sample["hashes"] != [digest(Path(f"{web_path}.{i}.png")) for i in range(5)]:
                raise ValueError("Inconsistent frame hashes")
            if len(set(sample["hashes"]))!=1:
                report["issues"].append([key,preference,ms,"unstable-reference"])
                continue
            if sample["hashes"]!=[digest(web_path)]*5:
                raise ValueError("Unstable indeterminate frame")
            native_path = consumer/f"{key}-{preference}-pending-{ms}.png"
            frames = [Image.open(path).convert("RGB") for path in (web_path,native_path)]
            if any(im.size!=(240*scale,200*scale) for im in frames):
                raise ValueError("Incorrect pending viewport")
            diff = ImageChops.difference(*(im.crop((0,0,240*scale,2*scale)) for im in frames))
            changed = sum(n for n,c in diff.getcolors(diff.width*diff.height) if any(c))
            report.setdefault("pending",{}).setdefault(key+"-"+preference,[]).append(
                dict(time=ms,changedPixels=changed,peak=max(ch[1] for ch in diff.getextrema()),native=digest(native_path)))
            if changed:
                report["issues"].append([key,preference,ms,"pending-pixels",changed])
        snapshots = [consumer/f"{key}-{preference}-pending-{t}.png" for t in (0,750,1500,2250,3000)]
        if digest(snapshots[0])!=digest(snapshots[-1]):
            report["issues"].append([key,preference,"loop-boundary"])
        if digest(snapshots[0])==digest(snapshots[2]):
            report["issues"].append([key,preference,"no-motion"])
(root/f"progress-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),report["issues"][:3])
sys.exit(int(bool(report["issues"])))
