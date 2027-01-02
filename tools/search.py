"""Compare SearchBox on the Rust renderer with frozen Chromium states."""
from context_regions import context_bounds
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageChops

from ruvis_pin import run_matrix
from context_matrix import provider_pairs

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:])
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="search-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads(Path("examples/search/test.json").read_bytes())
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == 14
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            if i:
                action = state["action"]
                expected = ({"clickAt": [237,32]} if action == "clear" else
                            {"type": action} if len(action) == 1 else {"key": action})
                assert actions[i-1] == expected
                steps.append(expected)
            assert len(state["fields"]) == 6
            steps.append({"tree": True})
            # The browser capture waits for the focus underline to finish.
            steps.append({"advanceMs": 300})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
            steps.extend({"inspect": f["name"]} for f in state["fields"])
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = run_matrix(cli, renderer, "rufluent-search", path, out / f"{name}.trace.json", *entry)
    data = json.loads(proc.stdout)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    for case in data["cases"]:
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and all(s["ok"] for s in result["steps"])
        yield result["steps"]


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    assert len(steps) == 10 * len(references[key]) - 1

    def geometry(index, name, actual, expected):
        error = max(abs(a-b) for a,b in zip(edges(actual), edges(expected)))
        metrics["maxEdge"] = max(metrics["maxEdge"], error)
        metrics["boxes"] += 1
        if error > 1:
            report["issues"].append([key,index,name,"geometry",error])

    for i, state in enumerate(references[key]):
        shot = f"{key}-{i}.png"
        assert state["hashes"] == [hashlib.sha256((reference/shot).read_bytes()).hexdigest()] * 5
        with Image.open(reference/shot) as a, Image.open(out/shot) as b:
            assert a.size == b.size == (320*scale, 336*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = {"viewport": diff}
        frame = {}
        metrics["frames"].append(frame)
        snapshot = steps[10*i]
        assert snapshot["action"] == "tree"
        nodes = snapshot["elements"]
        indexes = [j for j,node in enumerate(nodes) if node["role"] == "SearchBox"]
        assert len(indexes) == 6
        assert sum(n["role"] == "Button" for n in nodes) == sum(f["focus"] for f in state["fields"])
        inspection = steps[10*i+3:10*i+9]
        assert len(inspection) == 6
        for j, field, step in zip(indexes, state["fields"], inspection, strict=True):
            name, sem = field["name"], step["semantics"]
            assert step["action"] == "inspect" and sem["role"] == "SearchBox"
            assert not sem["accessibilityHidden"] and not sem["multiline"]
            ax, = [n for n in state["ax"] if n["role"] == "searchbox" and n["name"] == name]
            assert sem["focused"] == field["focus"] == ax.get("focused", False)
            for attr in ("name","disabled","readOnly","value"):
                assert sem[attr] == field[attr], (key, i, name, attr)
            assert nodes[j]["label"] == name and nodes[j]["type"] == "input"
            assert sem["invalid"] == (ax.get("invalid") == "true")
            geometry(i, name, step["layoutBounds"], field["editor"])
            geometry(i, name+" frame", nodes[j-2]["layoutBounds"], field["root"])
            geometry(i, name+" icon", nodes[j-1]["layoutBounds"], field["icons"][0])
            if field["focus"]:
                clear = nodes[j+1]
                assert clear["role"] == "Button" and clear["label"] == "clear"
                assert clear["disabled"] == (field["disabled"] or field["readOnly"])
                geometry(i, name+" clear", nodes[j+2]["layoutBounds"], field["icons"][1])
            x,y,right,bottom = edges(field["root"])
            regions[name] = diff.crop(context_bounds(diff.size, scale, (x, y, right, bottom), 4))
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


for job, steps in provider_pairs(jobs, Path("examples/search/src/App.rv"), run):
    compare(job["id"], job["scale"], steps)
events = json.loads(Path("examples/search/events.json").read_bytes())
for job in jobs:
    expected = []
    for index, frame in enumerate(references[job["id"]]):
        if index:
            expected.append(actions[index-1])
        log = "".join(kind[0].upper()+value+"|" for origin, _, kind, value in frame["trace"]
                      if origin == "DOM")
        expected.append({"assertVisible": f"Events {log}."})
    assert events == expected
event_jobs = [dict(job, scenario="examples/search/events.json") for job in jobs]
for job, steps in zip(event_jobs, run(event_jobs, "events", "examples/search/src/Events.rv"), strict=True):
    assert len(steps) == len(events)
    report["cases"][job["id"]]["events"] = len(steps)
(out/"report.json").write_text(json.dumps(report,indent=2))
sys.exit(int(bool(report["issues"])))
