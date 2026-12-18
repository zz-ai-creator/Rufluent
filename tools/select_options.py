"""Replay the public Select example against the pinned Chromium trace."""
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
import preview
from evidence import digest

cli, renderer, engine, reference = sys.argv[1:]
if engine not in ("quickjs","v8"):
    raise ValueError("Unsupported engine")
if reference != "--behavior" and (not reference.startswith("capture-") or Path(reference).name != reference):
    raise ValueError("Expected a capture directory name or --behavior")
folder = Path("target/select-options")
source = folder / reference if reference != "--behavior" else folder
root = source / ("results" if reference != "--behavior" else "behavior")
root.mkdir(exist_ok=True)
entry = Path("examples/select/App.ruvue")
ref = json.loads((source/("reference.json" if reference != "--behavior" else "behavior.json")).read_bytes())
labels = ["Color", "Locked", "Rejected", "Local"]
if ref["version"] != "9.75.0" or set(ref["cases"]) != {"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Invalid reference")
report = dict(engine=engine, cliSha256=digest(Path(cli)), issues=[], cases={})
for key, trace in ref["cases"].items():
    theme, scale = key.split("-")
    captured = [i for i,frame in enumerate(trace) if "hashes" in frame]
    if captured != ([] if reference == "--behavior" else [0,2,12,17]):
        raise ValueError("Incomplete screenshot set")
    steps, checks = [], []
    if len(trace) != 21:
        raise ValueError("Incomplete browser trace")
    for index, frame in enumerate(trace):
        action = frame["action"]
        if action == "replace":
            steps.append({"click":"Replace"})
        elif action == "label":
            steps.append({"clickAt":[28,25]})
        elif action != "rest":
            steps.append({"key":action})
        for label, expected in zip(labels, frame["controls"], strict=True):
            checks.append((index,label,expected,len(steps)))
            steps.append({"inspect":{"role":"Select","label":label}})
        if "hashes" in frame:
            if len(frame["hashes"]) != 5 or len(set(frame["hashes"])) != 1 or digest(source/f"{key}-{index}.png") != frame["hashes"][0]:
                raise ValueError("Unstable or stale browser reference")
            steps.append({"screenshot":(root/f"{key}-{index}-{engine}.png").as_posix()})
    replacements = ref["replacements"][key]
    if len(replacements)!=7:
        raise ValueError("Incomplete replacement trace")
    changes = []
    for n, state in enumerate(replacements):
        if state["events"] != trace[-1]["events"]:
            raise ValueError("Replacement dispatched a change")
        steps.append({"click":"Replace"})
        for label,value in zip(labels,state["values"],strict=True):
            changes.append((n,label,value,len(steps)))
            steps.append({"inspect":{"role":"Select","label":label}})
    scenario = root/f"{key}-{engine}.json"
    scenario.write_bytes(json.dumps(steps,indent=2).encode())
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
           "--theme",theme,"--scale",scale,"--engine",engine,"--json","--scenario",str(scenario)]
    result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    (root/f"{key}-{engine}-trace.json").write_bytes(result.stdout.encode())
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["engine"] != engine:
        raise RuntimeError(data["diagnostics"][:3])
    if len(data["steps"])!=len(steps) or not all(step["ok"] for step in data["steps"]):
        raise ValueError("Incomplete native trace")
    print(key,len(data["steps"]))
    issues = report["issues"]
    errors = []
    for index,label,expected,pos in checks:
        actual = data["steps"][pos]
        sem = actual["semantics"]
        fields = dict(role="Select",name=label,value=expected["text"],expanded=expected["open"],
                      description=expected["description"] or None,accessibilityHidden=False,
                      **{k:expected[k] for k in ["disabled","invalid","required","focused"]})
        for k,v in fields.items():
            if sem[k]!=v:
                issues.append([key,index,label,k,v,sem[k]])
        box = actual["layoutBounds"]
        error = max(abs(expected[k]-box[k]) for k in ("x","y","width","height"))
        errors.append(error)
        if error>1:
            issues.append([key,index,label,"geometry",expected,box])
    for n,label,value,pos in changes:
        actual = data["steps"][pos]["semantics"]["value"]
        if value != actual:
            issues.append([key,n,label,"replace",value,actual])
    expected_events = trace[-1]["events"]
    actual_events = data["events"]
    sites = {}
    for pos,(label,value) in enumerate(expected_events):
        for offset,name in enumerate(["update:modelValue","change"]):
            n = 2*pos+offset
            event = actual_events[n] if n<len(actual_events) else {}
            site = sites.setdefault(label,event.get("site"))
            if (event.get("args")!=[value] or event.get("name")!=name or event.get("site")!=site
                    or event.get("sequence")!=n+1):
                issues.append([key,n,"event",label,name,value,event])
    if len(actual_events)!=len(expected_events)*2 or len(set(sites.values()))!=len(sites):
        issues.append([key,"event count or source",len(actual_events),sites])
    images = {}
    for index,frame in enumerate(trace):
        if "hashes" not in frame:
            continue
        web = Image.open(source/f"{key}-{index}.png").convert("RGB")
        native = Image.open(root/f"{key}-{index}-{engine}.png").convert("RGB")
        if web.size != native.size:
            raise ValueError(native.size)
        diff = ImageChops.difference(web,native)
        counts = []
        for box in frame["controls"]:
            rect = [box["x"],box["y"],box["x"]+box["width"],box["y"]+box["height"]]
            crop = diff.crop(tuple(round(v*int(scale)) for v in rect))
            counts.append(sum(count for count, rgb in crop.getcolors(crop.width*crop.height) if rgb!=(0,0,0)))
        images[index] = counts
        if any(counts):
            issues.append([key,index,"pixels",counts])
    report["cases"][key] = dict(images=images,events=actual_events,boxes=len(errors),maxError=max(errors))
(root/f"{engine}.json").write_bytes(json.dumps(report,indent=2).encode())
print(len(report["issues"]),report["issues"][:4])
sys.exit(bool(report["issues"]))
