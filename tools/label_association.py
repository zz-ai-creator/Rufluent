"""Compare Label activation, focus and checkbox changes with the browser."""
import json
from pathlib import Path
import sys
import subprocess

from PIL import Image, ImageChops
from evidence import digest
from label_consumer import project

cli, renderer, engine = sys.argv[1:]
root = Path(".local/m10/label-association")
entry = Path("examples/label/CheckboxLabel.ruvue")
ref = root/"reference.json"
web = json.loads(ref.read_bytes())
assert web["version"] == "9.75.0" and set(web["cases"]) == {"light-1","light-2","dark-1","dark-2"}
files = [entry, ref, Path("tools/label_association.py"), Path("tools/label_consumer.py"),entry.with_name("Cargo.toml"),Path("crates/rufluent/src/index.ts"),
         Path("crates/rufluent/components/RTheme.ruvue"),
         *[Path("crates/rufluent/components/forms")/n for n in ("RLabel.ruvue","RCheckbox.ruvue")],
         *[Path("tools/reference")/n for n in ("label-association.jsx","label-association.cjs","stable.cjs","package-lock.json")]]
out, manifest = project(entry, engine)
report = dict(version=web["version"],engine=engine,cliSha256=digest(Path(cli)),
              sources={p.as_posix():digest(p) for p in files},cases={},issues=[])
for key, case in web["cases"].items():
    theme, scale = key.split("-")
    assert case["hashes"] == [digest(root/f"{key}.png")]*5
    def run(tag, steps):
        scenario = out/f"{engine}-{key}-{tag}.json"
        scenario.write_bytes(json.dumps(steps).encode())
        cmd = [cli,"test","--manifest-path",str(manifest),"--backend","ruvis","--ruvis-path",renderer,
               "--engine",engine,"--theme",theme,"--scale",scale,"--scenario",str(scenario),"--json"]
        result = subprocess.run(cmd,capture_output=True,encoding="utf8",timeout=150)
        data = json.loads(result.stdout)
        if not data["ok"] and tag != "named":
            raise RuntimeError(data["diagnostics"])
        assert data["engine"] == engine
        if data["ok"]:
            assert len(data["steps"]) == len(steps) and all(s["ok"] for s in data["steps"])
        return data
    labels = {"Permissions":"access", "Restricted":"locked"}
    native = out/f"{engine}-{key}.png"
    inspect = run("inspect",[{"inspect":label} for label in labels]+[{"screenshot":native.as_posix()}])
    points = {}
    for label, step in zip(labels, inspect["steps"][:-1], strict=True):
        semantic = step["semantics"]
        assert semantic["role"] == "Label" and semantic["labelFor"] == labels[label]
        box = step["bounds"]
        points[label] = [round(box["x"]+box["width"]/2),round(box["y"]+box["height"]/2)]
    traces = {}
    for tag in ("pointer","named"):
        traces[tag] = []
        steps = []
        for expected in case["trace"]:
            action = expected["action"]
            if action == "Space":
                steps.append({"key":"Space"})
            elif tag == "named":
                steps.append({"click":action})
            else:
                steps.extend([{"pointerDown":points[action]},{"pointerUp":points[action]}])
            result = run(tag,steps+[{"inspect":"Access"},{"inspect":"Locked"}])
            if tag == "named" and action == "Restricted":
                # Named activation requires an actionable target. Only the
                # pointer path models a browser click on a disabled target.
                if result["ok"] or len(result["diagnostics"]) != 1:
                    raise ValueError("Disabled activation must fail")
                error = result["diagnostics"][0]
                if (error["code"] != "RV9401" or error["action"] != "click" or
                        error["step"] != len(steps) or
                        'Step 3 {"click":"Restricted"}: Element is not actionable' != error["message"]):
                    raise ValueError(error)
                traces[tag].append(dict(action=action, rejected=error["code"]))
                continue
            if not result["ok"]:
                raise ValueError(result["diagnostics"])
            a,b = [s["semantics"] for s in result["steps"][-2:]]
            assert b["disabled"] and not (a["focused"] and b["focused"])
            actual = dict(action=action,access=a["checked"],locked=b["checked"],
                          focus="access" if a["focused"] else "locked" if b["focused"] else "",
                          changes=[e["args"][0] for e in result["events"] if e["name"]=="change"])
            traces[tag].append(actual)
            if actual != expected:
                report["issues"].append([key,tag,action,actual])
    images = [Image.open(path).convert("RGB") for path in (native,root/f"{key}.png")]
    assert images[0].size == images[1].size
    delta = ImageChops.difference(*images)
    pixels = sum(rgb!=(0,0,0) for rgb in zip(*(band.tobytes() for band in delta.split())))
    if pixels:
        report["issues"].append([key,"pixels",pixels])
    report["cases"][key] = dict(traces=traces,points=points,native=digest(native),differentPixels=pixels)
editor = entry.with_name("Association.ruvue")
scenario = entry.with_name("Association.json")
for source in (editor, scenario):
    report["sources"][source.as_posix()] = digest(source)
editor_dir, editor_manifest = project(editor, engine)
for key, case in report["cases"].items():
    theme,scale = key.split("-")
    cmd = [cli,"test","--manifest-path",str(editor_manifest),"--backend","ruvis","--ruvis-path",renderer,
           "--engine",engine,"--theme",theme,"--scale",scale,"--scenario",str(scenario),"--json"]
    trace = json.loads(subprocess.run(cmd,capture_output=True,timeout=150).stdout)
    (editor_dir/f"{key}.json").write_bytes(json.dumps(trace).encode())
    if (not trace["ok"] or trace["diagnostics"] or trace["engine"] != engine or
            len(trace["steps"]) != 14 or not all(step["ok"] for step in trace["steps"])):
        raise ValueError(trace["diagnostics"])
    removed, editor_state, restored = [trace["steps"][i]["semantics"] for i in (5,8,10)]
    if removed["labelFor"] is not None or editor_state["focused"] or restored["labelFor"] != "entry":
        raise ValueError("Association did not follow the current target")
    case["editorSteps"] = len(trace["steps"])
(out/"results.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(engine,report["issues"][:4])
sys.exit(int(bool(report["issues"])))
