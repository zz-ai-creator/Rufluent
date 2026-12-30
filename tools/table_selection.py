"""Compare the Rust selection cells to stable React browser states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Assertions required")
cli, renderer, reference = map(Path, sys.argv[1:4])
appearances = sys.argv[4:] == ["--appearances"]
assert appearances or len(sys.argv)==4
entry = "examples/tables/src/" + ("Appearance.rv" if appearances else "Selection.rv")
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="table-appearance-" if appearances else "table-selection-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
roles = {"table":"Table", "tr":"Row", "td":"Cell", "th":"ColumnHeader"}


def edges(b):
    return b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]


def compare(theme, scale):
    key = f"{theme}-{scale}"
    web = json.loads((reference / (key + ".json")).read_bytes())
    states = web["states"]
    assert web["version"] == "9.75.0"
    assert [s["action"] for s in states] == [
        None, "Tab", "Space", "Tab", "Space", "Tab", "Space", "Shift+Tab",
        [140,116], {"click":[38,116]}, {"click":[38,33]}, {"click":[18,72]},
        {"click":[38,242]}, {"click":[38,206]}, [632,466], 332, 640]
    assert states[-1]["log"] == "History ADNNADAI."
    selected = [b["background"] for b in states[2]["boxes"] if b["tag"] == "tr"][1:3]
    assert len(selected) == 2 and all((color.startswith("rgb(")) == appearances for color in selected)
    assert not appearances or selected[0] != selected[1]
    assert any(n.get("checked") == "mixed" for n in states[4]["ax"])
    assert all(len([b for b in state["boxes"] if b["tag"] == "td" and b["width"] == 44]) == 6
               for state in states)
    metrics = report["cases"][key] = {"steps":0, "boxes":0, "maxEdge":0, "regions":{}}
    args = ["-p", "rufluent-tables", entry, "--engine", "native",
            "--ruvis-path", renderer, "--theme", theme, "--scale", str(scale), "--motion", "reduce", "--json"]

    def invoke(command, *extra):
        proc = subprocess.run([cli, command, *args, *extra], capture_output=True)
        (out / f"{key}.{command}.json").write_bytes(proc.stdout)
        data = json.loads(proc.stdout)
        assert not proc.returncode and data["ok"], str(data["diagnostics"])[:500]
        return data

    def check_box(index, name, actual, expected):
        delta = max(abs(a-b) for a,b in zip(edges(actual),edges(expected)))
        metrics["boxes"] += 1
        metrics["maxEdge"] = max(metrics["maxEdge"], delta)
        if delta > 1 or (expected["width"] == 44 and actual["width"] != 44):
            report["issues"].append([key,index,name,"edge",actual,expected])

    tree = invoke("tree")
    nodes = [n for n in tree["elements"] if n["role"] in roles.values()]
    boxes = [b for b in states[0]["boxes"] if b["tag"] in roles]
    assert len(nodes) == len(boxes) == 26
    for n, b in zip(nodes, boxes):
        assert n["role"] == roles[b["tag"]] and n["type"] == b["tag"]
        check_box(0, n["label"], n["layoutBounds"], b)
    for role in ("Cell", "ColumnHeader", "Table"):
        actual = sorted(n["label"] or "" for n in nodes if n["role"] == role)
        expected = sorted(n["name"] for n in states[0]["ax"] if n["role"] == role.lower())
        if actual != expected:
            report["issues"].append([key,role,"names",actual,expected])
    actions, checks = [], []
    for index, state in enumerate(states):
        action = state["action"]
        if isinstance(action, str):
            actions.append({"key":action})
        elif isinstance(action, list):
            actions.append({"pointerMove":action})
        elif isinstance(action, dict):
            actions.extend({k:action["click"]} for k in ("pointerMove","pointerDown","pointerUp"))
        elif action:
            actions.append({"setViewport":{"width":action,"height":480,"scale":scale}})
        fields = {n["name"]:n for n in state["ax"] if n["role"] in ("checkbox","radio")}
        assert len(fields) == 5
        actions.extend([{"advanceMs":300},{"assertVisible":state["log"]}])
        focus = state["focus"]
        actions.append({"assertFocused":{"role":fields[focus]["role"].capitalize(),"label":focus} if focus else None})
        for b in state["boxes"]:
            if b["tag"] not in ("input","table"):
                continue
            name = b["label"]
            expected = {"name":name, "role":"Table", "focused":False}
            if b["tag"] == "input":
                field = fields[name]
                value = "mixed" if b["mixed"] else b["checked"]
                assert str(value).lower() == field["checked"]
                expected.update(role=field["role"].capitalize(),checked=value,focused=focus==name)
            checks.append((len(actions),index,expected,b))
            actions.append({"inspect":{"role":expected["role"],"label":name}})
        actions.append({"screenshot":(out / state["shot"]).as_posix()})
    scenario = out / f"{key}.json"
    scenario.write_text(json.dumps(actions,indent=2))
    data = invoke("test", "--scenario", scenario)
    assert data["behavior"] == "rust" and not data["requiresVm"]
    assert len(actions) == len(data["steps"]) and all(s["ok"] for s in data["steps"])
    metrics["steps"] = len(actions)
    for idx,index,expected,b in checks:
        step = data["steps"][idx]
        sem = step["semantics"]
        assert not sem["accessibilityHidden"] and not sem["disabled"]
        for field,value in expected.items():
            if sem[field] != value:
                report["issues"].append([key,index,expected["name"],field,sem[field],value])
        check_box(index,expected["name"],step["layoutBounds"],b)
    for index,state in enumerate(states):
        shot = state["shot"]
        assert state["frames"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()]*5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            w = 332 if index==15 else 640
            assert a.size == b.size == (w*scale,480*scale)
            r,g,blue = ImageChops.difference(a.convert("RGB"),b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),blue)
        regions = metrics["regions"][index] = {}
        for i,box in enumerate([{"tag":"viewport","x":0,"y":0,"width":w,"height":480}, *state["boxes"]]):
            crop = diff.crop(tuple(round(v*scale) for v in edges(box)))
            assert crop.width and crop.height
            over = sum(crop.histogram()[9:])
            name = f'{i}-{box["tag"]}'
            if box["tag"] == "tr":
                flat = diff.getpixel((round((box["x"]+48)*scale),round((box["y"]+box["height"]/2)*scale)))
                if flat > 1:
                    report["issues"].append([key,index,name,"flat",flat])
            regions[name] = [over,crop.getextrema()[1]]
            if over > crop.width*crop.height*.01:
                report["issues"].append([key,index,name,"pixels",over])
    for folder in (out, reference):
        with Image.open(folder/states[14]["shot"]) as a, Image.open(folder/states[-1]["shot"]) as b:
            if a.convert("RGB").tobytes() != b.convert("RGB").tobytes():
                report["issues"].append([key,"restore",folder.name])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


for theme in ("light","dark"):
    for scale in (1,2):
        compare(theme,scale)
sys.exit(int(bool(report["issues"])))
