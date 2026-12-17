"""Contrast group layout, pointer activation and keyboard traversal separately."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageChops
import preview
from evidence import digest

cli,renderer,engine = sys.argv[1:]
entry = Path("examples/radio-group/App.ruvue")
root = Path(".local/m10/radio-group")
web = json.loads((root/"reference.json").read_text())
files = [entry,entry.with_name("Groups.ruvue"),Path("tools/radio_group.py"),Path("tools/preview.py"),
         *[Path("crates/rufluent/components")/name for name in ("RTheme.ruvue","forms/RRadio.ruvue","forms/RRadioGroup.ruvue")],
         *[Path("tools/reference")/name for name in ("radio-group.cjs","radio-group.jsx","stable.cjs","package-lock.json")]]
report = dict(sources={f.as_posix():digest(f) for f in files},cliSha256=digest(Path(cli)),engine=engine,
              version=web["version"],browser=web["browser"],cases={},issues=[])
if web["version"]!="9.75.0" or set(web["cases"])!={"light-1","light-2","dark-1","dark-2"}:
    raise ValueError("Wrong React matrix")


def edges(b):
    return b["x"],b["y"],b["x"]+b["width"],b["y"]+b["height"]


for key,ref in web["cases"].items():
    theme,ratio = key.split("-")
    scale = int(ratio)
    if ref["hashes"]!=[digest(root/(key+".png"))]*5:
        raise ValueError("Unstable reference")
    def run(action,steps=None):
        cmd = [cli,action,str(entry),"--backend","ruvis","--ruvis-path",renderer,"--engine",engine,
               "--theme",theme,"--scale",ratio,"--json"]
        if steps:
            scenario = root/f"{key}-{engine}.json"
            scenario.write_text(json.dumps(steps))
            cmd.extend(["--scenario",str(scenario)])
        proc = preview.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(proc.stdout)
        if proc.returncode or not data["ok"]:
            diagnostic = data["diagnostics"][0]["message"]
            if diagnostic.startswith("Step "):
                return {"failure":diagnostic}
            raise RuntimeError(diagnostic)
        if data["engine"]!=engine or steps and len(data["steps"])!=len(steps):
            raise ValueError("Incomplete replay")
        return data
    native = root/f"{key}-{engine}.png"
    capture = run("test",[{"screenshot":native.as_posix()}])
    if "failure" in capture:
        raise RuntimeError(capture)
    nodes = run("tree")["elements"]
    indices = [i for i,n in enumerate(nodes) if n["role"]=="Radio"]
    labels = [nodes[i]["label"] for i in indices]
    if len(indices)!=12:
        raise ValueError("Missing radios")
    case = report["cases"][key] = dict(reference=ref,native=digest(native),geometry=[])
    case["groups"] = [n["label"] for n in nodes if n["role"]=="RadioGroup"]
    if case["groups"]!=["vertical","horizontal","horizontal-stacked"]:
        report["issues"].append([key,"groups"])
    a,b = [Image.open(p).convert("RGB") for p in (root/(key+".png"),native)]
    diff = ImageChops.difference(a,b)
    case["changedPixels"] = sum(n for n,c in diff.getcolors(diff.width*diff.height) if c!=(0,0,0))
    for i,row in zip(indices,ref["rows"],strict=True):
        for tag,offset in (("root",0),("indicator",1),("caption",2+int(nodes[i]["checked"]))):
            actual = nodes[i+offset]["layoutBounds"]
            error = max(abs(v-w) for v,w in zip(edges(actual),edges(row[tag])))
            case["geometry"].append(dict(label=nodes[i]["label"],part=tag,bounds=actual,paint=nodes[i+offset]["bounds"],error=error))
            if error>1:
                report["issues"].append([key,nodes[i]["label"],tag,error])
    for kind in ("pointer","trace","arrows"):
        sequence = ref["trace"][1:5] if kind=="arrows" else ref[kind]
        steps = [{"click":ref["trace"][0]["focused"]}] if kind=="arrows" else []
        for state in sequence:
            if kind!="pointer":
                steps.extend([{"key":state["key"]},{"assertFocused":state["focused"]}])
            else:
                box = ref["rows"][state["index"]]["root"]
                point = [round(box["x"]+12),round(box["y"]+12)]
                steps.extend([{"pointerMove":point},{"pointerDown":point},{"pointerUp":point}])
            for label in labels:
                steps.append({"assertSemantics":dict(label=label,role="Radio",checked=label in state["selected"])})
        data = run("test",steps)
        failure = data.get("failure")
        events = data.get("events",[])
        expected = [(name,[v]) for _,v in sequence[-1]["changes"] for name in ("update:modelValue","change")]
        if not failure and [(e["name"],e["args"]) for e in events]!=expected:
            failure = "Incorrect update and change order"
        case[kind] = dict(firstFailure=failure,events=events,steps=len(data.get("steps",[])))
        if failure:
            report["issues"].append([key,kind,failure])
Path(f"catalog/radio-group-{engine}.json").write_text(json.dumps(report,indent=2)+"\n",newline="\n")
print(engine,len(report["issues"]),case["pointer"]["firstFailure"],case["trace"]["firstFailure"])
sys.exit(int(bool(report["issues"])))
