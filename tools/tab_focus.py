"""Compare automatic activation, controlled rejection and disabled tabs."""
import json
from pathlib import Path
import sys
import preview
from PIL import Image, ImageChops
from evidence import digest

cli, renderer, engine = sys.argv[1:]
root = Path("target/tab-focus")
entry = Path("examples/tabs/Focus.ruvue")
reference = json.loads((root/"reference.json").read_bytes())
assert reference["version"]=="9.75.0" and set(reference["cases"])=={"light-1","light-2","dark-1","dark-2"}
names = [f"{title} {i}" for i in range(3) for title in ("One","Two")]
report = dict(engine=engine,cli=digest(Path(cli)),cases={},issues=[])
for key,case in reference["cases"].items():
    theme,scale = key.split("-")
    steps,checks = [],[]
    assert len(case["trace"])==12
    for row in case["trace"]:
        action = row["action"]
        steps.append({"click":action[6:]} if action.startswith("click:") else {"key":action})
        steps.append({"assertFocused":names[row["focused"]] if row["focused"]>=0 else "After"})
        if "hashes" in row:
            assert row["hashes"]==[digest(root/f"{key}.png")]*5
            steps.append({"screenshot":(root/f"{key}-{engine}.png").as_posix()})
        for i,label in enumerate(names):
            checks.append((len(steps),i,row))
            steps.append({"inspect":label})
    path = root/f"{key}-{engine}.json"
    path.write_bytes(json.dumps(steps).encode())
    cmd = [cli,"test",str(entry),"--backend","ruvis","--ruvis-path",renderer,
           "--theme",theme,"--scale",scale,"--engine",engine,"--json","--scenario",str(path)]
    result = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
    path.with_suffix(".trace.json").write_bytes(result.stdout.encode())
    data = json.loads(result.stdout)
    if result.returncode or not data["ok"] or data["engine"]!=engine or len(data["steps"])!=len(steps):
        raise RuntimeError(data.get("diagnostics"))
    for n,i,row in checks:
        sem = data["steps"][n]["semantics"]
        expected = dict(role="Tab",disabled=i>=4,selected=None if i>=4 else i in row["selected"],
                        focused=i==row["focused"],accessibilityHidden=False)
        for attr,value in expected.items():
            if sem[attr]!=value:
                report["issues"].append([key,n,names[i],attr,value,sem[attr]])
    web = Image.open(root/f"{key}.png").convert("RGB")
    native = Image.open(root/f"{key}-{engine}.png").convert("RGB")
    assert native.size == web.size
    # Compare the first tab row, excluding the platform-specific button below.
    diff = ImageChops.difference(web,native).crop((0,0,web.width,44*int(scale)))
    if diff.getbbox():
        report["issues"].append([key,"focusPixels",sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))])
    wanted = []
    chosen = ["one","one"]
    for group,value in case["trace"][-1]["changes"]:
        if value!=chosen[group]:
            wanted.append(["update:modelValue",[value]])
        if group==0:
            chosen[group]=value
        wanted.append(["tabSelect",[value]])
    events = [[e["name"],e["args"]] for e in data["events"]]
    if events!=wanted:
        report["issues"].append([key,"events",wanted,events])
    report["cases"][key]=dict(steps=len(steps),events=events)
(root/f"{engine}.json").write_bytes(json.dumps(report,indent=2).encode())
print(engine,len(report["issues"]),report["issues"][:3])
sys.exit(bool(report["issues"]))
