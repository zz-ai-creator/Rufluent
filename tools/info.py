"""Compare InfoButton on the Rust renderer with frozen Chromium states."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import ruvis_pin
from context_regions import add_context_box, frame_regions

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("Enable assertions")

cli, renderer, reference = map(Path, sys.argv[1:])
env = ruvis_pin.environment(renderer)
out = Path(tempfile.mkdtemp(dir="target/rust", prefix="info-")).resolve()
print(out, flush=True)
report = {"cli": hashlib.sha256(cli.read_bytes()).hexdigest(), "cases": {}, "issues": []}
actions = json.loads(Path("examples/info/test.json").read_bytes())
jobs = []
references = {}


def edges(box):
    return box["x"], box["y"], box["x"]+box["width"], box["y"]+box["height"]


for theme in ("light", "dark"):
    for scale in (1, 2):
        key = f"{theme}-{scale}"
        web = json.loads((reference / f"{key}.json").read_bytes())
        assert web["version"] == "9.75.0" and len(web["states"]) == 16
        references[key] = web["states"]
        steps = []
        for i, state in enumerate(web["states"]):
            if i:
                action = state["action"]
                if state.get("point"):
                    point = list(map(round, state["point"]))
                kind = {"EndHover":"pointerMove", "down":"pointerDown", "up":"pointerUp",
                        "outside":"clickAt", "Code":"clickAt"}.get(action)
                expected = {kind: point} if kind else {"key": action}
                assert actions[i-1] == expected
                steps.append(expected)
            steps.append({"advanceMs": 32})
            steps.append({"tree": True})
            steps.append({"screenshot": (out / f"{key}-{i}.png").as_posix()})
        path = out / f"{key}.json"
        path.write_text(json.dumps(steps, indent=2))
        jobs.append(dict(id=key, scale=scale, theme=theme, scenario=str(path), motion="reduce"))


def run(matrix, name, *entry):
    path = out / f"{name}.json"
    path.write_text(json.dumps(matrix, indent=2))
    proc = subprocess.run([cli, "test", "-p", "rufluent-info", *entry, "--engine", "native",
                           *ruvis_pin.renderer_args(renderer), "--matrix", path, "--json"], capture_output=True, env=env)
    (out / f"{name}.trace.json").write_bytes(proc.stdout)
    data = json.loads(proc.stdout)
    assert [c["id"] for c in data["cases"]] == [j["id"] for j in matrix]
    assert not proc.returncode, out
    ruvis_pin.record_hosts(data, renderer, env, out / f"{name}.pin.json", out / f"{name}.trace.json")
    for case in data["cases"]:
        result = case["result"]
        assert case["exitCode"] == 0 and result["ok"] and not result["requiresVm"]
        assert result["behavior"] == "rust" and all(s["ok"] for s in result["steps"])
        yield result["steps"]


def compare(key, scale, steps):
    metrics = report["cases"][key] = dict(steps=len(steps), maxEdge=0, boxes=0, frames=[])
    assert len(steps) == 63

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
            assert a.size == b.size == (480*scale, 400*scale)
            r,g,b = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
        diff = ImageChops.lighter(ImageChops.lighter(r,g),b)
        regions = frame_regions(out, shot, diff)
        frame = {}
        metrics["frames"].append(frame)
        snapshot = steps[4*i+1]
        assert snapshot["action"] == "tree"
        nodes = snapshot["elements"]
        controls = [n for n in nodes if n["role"] in ("Button", "Note")]
        for role in ("button","note"):
            actual = [n for n in controls if n["role"].lower() == role]
            expected = [n for n in state["ax"] if n["role"] == role]
            assert len(actual) == len(expected), (key,i,role)
            # CDP may serialize nested AX buttons after their siblings.
            # Match unique names. Keyboard order is tested by each focused state.
            assert len({n["name"] for n in expected}) == len(expected)
            for ax in expected:
                n, = [item for item in actual if (item["label"] or "") == ax["name"]]
                for attr, value in [("name",n["label"] or ""), ("expanded",n["expanded"]), ("focused",n["focused"])]:
                    if value != ax.get(attr, False if attr=="focused" else None):
                        report["issues"].append([key,i,role,attr,value,ax.get(attr)])
        groups = {}
        for j, n in enumerate(nodes):
            if n["role"] == "Button":
                if n["label"] == "Continue":
                    groups["fui-Button"] = [n]
                else:
                    groups.setdefault("fui-InfoButton", []).append(n)
                    groups.setdefault("fui-Icon", []).append(nodes[j+1])
            if n["role"] == "Note":
                groups["fui-PopoverSurface"] = [n]
                assert any(t["text"] == state["note"] or t["label"] == state["note"] for t in nodes)
            if n["type"] == "label":
                groups.setdefault("fui-Label", []).append(n)
                groups.setdefault("fui-InfoLabel", []).append(nodes[j-1])
        for j, box in enumerate(state["boxes"]):
            kind = box["kind"]
            name = f"{j}-{kind}"
            if kind != "arrow":
                geometry(i,name,groups[kind].pop(0)["layoutBounds"],box)
            add_context_box(regions, name, scale, edges(box))
        assert not any(groups.values())
        for name, region in regions.items():
            over = sum(region.histogram()[9:])
            frame[name] = [over, region.getextrema()[1]]
            if over > 0.01 * region.width * region.height:
                report["issues"].append([key,i,name,"pixels",over])
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(key,metrics["steps"],metrics["maxEdge"],len(report["issues"]),flush=True)


def themed_runs(matrix, name, entry):
    # info.cjs keeps the browser's default light preference for both providers.
    # Mirror info.jsx by choosing the provider independently of the OS theme.
    source = Path("examples/info/src") / entry
    template = source.read_bytes()
    assert template.count(b"<RFluentProvider>") == 1
    for theme, provider in (("light", "webLight"), ("dark", "webDark")):
        cases = [dict(job, theme="light") for job in matrix if job["theme"] == theme]
        assert [job["id"] for job in cases] == [f"{theme}-1", f"{theme}-2"]
        data = template.replace(b"<RFluentProvider>", f'<RFluentProvider theme="{provider}">'.encode())
        # The CLI requires a package-local entry. Keep its path stable for a
        # given source and retain both input hashes in the capture directory.
        digest = hashlib.sha256(data).hexdigest()
        path = source.parents[1] / "target" / "info" / digest / entry
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(data)
        assert path.read_bytes() == data
        key = f"{name}-{theme}"
        report.setdefault("sources", {})[key] = dict(
            entry=str(source), original=hashlib.sha256(template).hexdigest(),
            fixture=str(path), sha256=digest, provider=provider, preference="light",
        )
        yield from run(cases, key, str(path.resolve()))


for job, steps in zip(jobs, themed_runs(jobs, "matrix", "App.rv"), strict=True):
    compare(job["id"], job["scale"], steps)
event_jobs = []
for job in jobs:
    steps = []
    for i,state in enumerate(references[job["id"]]):
        if i:
            steps.append(actions[i-1])
        history = state["history"].copy()
        if i >= 13:
            history.insert(5, "!")
        steps.extend([{"advanceMs":32}, {"assertVisible":"Log "+"".join(history)+"."}])
    path = out / (job["id"]+"-events.json")
    path.write_text(json.dumps(steps,indent=2))
    event_jobs.append(dict(job,scenario=str(path)))
for job, steps in zip(event_jobs, themed_runs(event_jobs, "events", "Events.rv"), strict=True):
    assert len(steps)==47
    report["cases"][job["id"]]["events"]=len(steps)
(out/"report.json").write_text(json.dumps(report,indent=2))
sys.exit(int(bool(report["issues"])))
